#include <cmath>
#include <cstdint>
#include <random>
#include <pybind11/pybind11.h>

namespace py = pybind11;

static double q_function(double x) {
    return 0.5 * std::erfc(x / std::sqrt(2.0));
}

static double simulate_ber(double snr_db, std::uint64_t num_bits, std::uint64_t seed) {
    std::mt19937_64 rng(seed);
    std::uniform_int_distribution<int> bit_dist(0, 1);
    const double snr_linear = std::pow(10.0, snr_db / 10.0);
    const double noise_sigma = std::sqrt(1.0 / (2.0 * snr_linear));
    std::normal_distribution<double> noise_dist(0.0, noise_sigma);

    std::uint64_t errors = 0;
    for (std::uint64_t i = 0; i < num_bits; ++i) {
        int bit = bit_dist(rng);
        double symbol = (bit == 0) ? -1.0 : 1.0;
        double received = symbol + noise_dist(rng);
        int detected = (received >= 0.0) ? 1 : 0;
        if (detected != bit) {
            ++errors;
        }
    }
    return static_cast<double>(errors) / static_cast<double>(num_bits);
}

PYBIND11_MODULE(bpsk_sim, m) {
    m.doc() = "BPSK AWGN BER simulator";
    m.def("simulate_ber", &simulate_ber,
          py::arg("snr_db"), py::arg("num_bits"), py::arg("seed") = 0,
          "Simulate BPSK BER for a given SNR (dB) and number of bits.");
}
