#include <cmath>
#include <cstdint>
#include <iostream>
#include <random>
#include <string>

static double q_function(double x) {
    return 0.5 * std::erfc(x / std::sqrt(2.0));
}

static double theoretical_ber(double snr_db) {
    const double snr_linear = std::pow(10.0, snr_db / 10.0);
    return q_function(std::sqrt(2.0 * snr_linear));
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

int main(int argc, char* argv[]) {
    if (argc < 3) {
        std::cerr << "Usage: " << argv[0] << " <snr_db> <num_bits> [seed]" << std::endl;
        return 1;
    }

    const double snr_db = std::stod(argv[1]);
    const std::uint64_t num_bits = static_cast<std::uint64_t>(std::stoull(argv[2]));
    const std::uint64_t seed = (argc >= 4) ? static_cast<std::uint64_t>(std::stoull(argv[3])) : 12345ULL;

    const double ber = simulate_ber(snr_db, num_bits, seed);
    const double theory = theoretical_ber(snr_db);

    std::cout << "SNR=" << snr_db
              << " dB  simulated BER=" << ber
              << "  theoretical BER=" << theory << std::endl;

    return 0;
}
