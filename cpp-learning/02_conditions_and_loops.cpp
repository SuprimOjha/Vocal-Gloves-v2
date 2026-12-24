#include <iostream>

int main() {
    int score = 76;

    if (score >= 80) {
        std::cout << "Excellent\n";
    } else if (score >= 50) {
        std::cout << "Passed\n";
    } else {
        std::cout << "Keep practising\n";
    }

    std::cout << "Counting with for:\n";
    for (int number = 1; number <= 5; ++number) {
        std::cout << number << ' ';
    }

    std::cout << "\nCounting with while:\n";
    int countdown = 3;
    while (countdown > 0) {
        std::cout << countdown << ' ';
        --countdown;
    }

    std::cout << '\n';
    return 0;
}
