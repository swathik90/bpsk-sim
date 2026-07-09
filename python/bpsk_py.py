import argparse
import sys
import time
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt
from math import erfc


def q_function(x: np.ndarray) -> np.ndarray:
    return 0.5 * erfc(x / np.sqrt(2.0))


def theoretical_ber(snr_db: float) -> float:
    snr_linear = 10.0 ** (snr_db / 10.0)
    return float(q_function(np.sqrt(2.0 * snr_linear)))


def simulate_ber_python(snr_db: float, num_bits: int, seed: int | None = None) -> float:
    rng = np.random.default_rng(seed)
    bits = rng.integers(0, 2, size=num_bits, dtype=np.int8)
    symbols = bits * 2 - 1

    snr_linear = 10.0 ** (snr_db / 10.0)
    noise_sigma = np.sqrt(1.0 / (2.0 * snr_linear))
    noise = rng.normal(0.0, noise_sigma, size=num_bits)

    received = symbols + noise
    detected = (received >= 0.0).astype(np.uint8)
    errors = np.count_nonzero(detected != bits)
    return errors / num_bits


def find_cpp_module() -> None:
    if "bpsk_sim" in sys.modules:
        return

    root = Path(__file__).resolve().parent.parent
    candidates = [
        root / "build" / "Release",
        root / "build",
        root / "build" / "Debug",
        root / "build" / "Release" / "bpsk_sim.cp311-win_amd64.pyd",
    ]

    for candidate in candidates:
        if candidate.is_dir() or candidate.is_file():
            sys.path.insert(0, str(candidate))
            try:
                import bpsk_sim  # type: ignore
                return
            except ImportError:
                sys.path.pop(0)

    raise ImportError(
        "C++ binding not available; build the pybind11 module first and make sure 'build/Release' is on PYTHONPATH."
    )


def simulate_ber_cpp(snr_db: float, num_bits: int, seed: int | None = None) -> float:
    find_cpp_module()
    import bpsk_sim
    return bpsk_sim.simulate_ber(snr_db, num_bits, seed if seed is not None else 0)


def compare_backends(snr_values, num_bits: int, seed: int | None = None):
    python_sims = [simulate_ber_python(snr_db, num_bits, seed) for snr_db in snr_values]
    cpp_sims = [simulate_ber_cpp(snr_db, num_bits, seed) for snr_db in snr_values]
    return python_sims, cpp_sims


def time_function(func, *args, runs: int = 1):
    start = time.perf_counter()
    result = None
    for _ in range(runs):
        result = func(*args)
    end = time.perf_counter()
    return result, (end - start) / runs


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="BPSK over AWGN BER simulator"
    )
    parser.add_argument("--snr-start", type=float, default=-4.0)
    parser.add_argument("--snr-stop", type=float, default=10.0)
    parser.add_argument("--snr-step", type=float, default=2.0)
    parser.add_argument("--num-bits", type=int, default=1_000_000)
    parser.add_argument("--seed", type=int, default=12345)
    parser.add_argument("--plot", action="store_true")
    parser.add_argument("--save-plot", default="bpsk_awgn_ber.png")
    parser.add_argument("--use-cpp", action="store_true")
    parser.add_argument("--compare-backends", action="store_true",
                        help="Compare Python and C++ simulation curves against theory.")
    parser.add_argument("--benchmark", action="store_true",
                        help="Run a speed comparison between Python and C++ backends.")
    parser.add_argument("--benchmark-snr", type=float, default=0.0,
                        help="SNR value used for benchmark timing.")
    parser.add_argument("--benchmark-num-bits", type=int, default=1_000_000,
                        help="Number of bits used for benchmark timing.")
    parser.add_argument("--benchmark-runs", type=int, default=3,
                        help="Number of repeated runs used for benchmark timing.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    snr_values = np.arange(args.snr_start, args.snr_stop + 1e-9, args.snr_step)

    if args.benchmark:
        print("Benchmarking Python vs C++ backends")
        python_result, python_time = time_function(
            simulate_ber_python,
            args.benchmark_snr,
            args.benchmark_num_bits,
            args.seed,
            runs=args.benchmark_runs,
        )
        print(
            f"Python:  BER={python_result:.6e}, avg time={python_time:.4f}s over {args.benchmark_runs} runs"
        )

        try:
            cpp_result, cpp_time = time_function(
                simulate_ber_cpp,
                args.benchmark_snr,
                args.benchmark_num_bits,
                args.seed,
                runs=args.benchmark_runs,
            )
            print(
                f"C++:     BER={cpp_result:.6e}, avg time={cpp_time:.4f}s over {args.benchmark_runs} runs"
            )
        except ImportError as exc:
            print(str(exc))
            print("Build the pybind11 module first to benchmark the C++ backend.")
        print()

    if args.compare_backends:
        print("Comparing Python and C++ backends against theory")
        python_sims, cpp_sims = compare_backends(snr_values, args.num_bits, args.seed)
        theory_ber = [theoretical_ber(snr_db) for snr_db in snr_values]
        for snr_db, py_ber, cpp_ber, theory in zip(snr_values, python_sims, cpp_sims, theory_ber):
            print(
                f"SNR={snr_db:5.1f} dB  python BER={py_ber:.3e}  cpp BER={cpp_ber:.3e}  theory={theory:.3e}"
            )
        if args.plot:
            plt.figure(figsize=(8, 5))
            plt.semilogy(snr_values, theory_ber, "-", label="theory")
            plt.semilogy(snr_values, python_sims, "o-", label="Python simulation")
            plt.semilogy(snr_values, cpp_sims, "s-", label="C++ simulation")
            plt.grid(True, which="both", linestyle="--", alpha=0.6)
            plt.xlabel("SNR (dB)")
            plt.ylabel("Bit Error Rate")
            plt.title(f"BPSK over AWGN comparison ({args.num_bits:,} bits)")
            plt.legend()
            plt.tight_layout()
            plt.savefig(args.save_plot, dpi=150)
            print(f"Saved comparison plot to {args.save_plot}")
            plt.show()
        return

    sim_ber = []
    theory_ber = []
    for snr_db in snr_values:
        if args.use_cpp:
            ber = simulate_ber_cpp(snr_db, args.num_bits, args.seed)
        else:
            ber = simulate_ber_python(snr_db, args.num_bits, args.seed)

        sim_ber.append(ber)
        theory_ber.append(theoretical_ber(snr_db))
        print(
            f"SNR={snr_db:5.1f} dB  simulated BER={ber:.3e}  theoretical BER={theory_ber[-1]:.3e}"
        )

    sim_ber = np.array(sim_ber)
    theory_ber = np.array(theory_ber)

    if args.plot:
        plt.figure(figsize=(8, 5))
        plt.semilogy(snr_values, theory_ber, "-", label="theory")
        plt.semilogy(snr_values, sim_ber, "o", label="simulation")
        plt.grid(True, which="both", linestyle="--", alpha=0.6)
        plt.xlabel("SNR (dB)")
        plt.ylabel("Bit Error Rate")
        plt.title(f"BPSK over AWGN ({args.num_bits:,} bits per point)")
        plt.legend()
        plt.tight_layout()
        plt.savefig(args.save_plot, dpi=150)
        print(f"Saved plot to {args.save_plot}")
        plt.show()


if __name__ == "__main__":
    main()
