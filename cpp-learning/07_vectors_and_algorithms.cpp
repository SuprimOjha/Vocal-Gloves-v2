#include <algorithm>
#include <iostream>
#include <vector>

int main() {
    std::vector<int> values = {8, 3, 10, 2};

    values.push_back(6);
    std::sort(values.begin(), values.end());

    std::cout << "Sorted values: ";
    for (int value : values) {
        std::cout << value << ' ';
    }

    const auto largest = std::max_element(values.begin(), values.end());
    if (largest != values.end()) {
        std::cout << "\nLargest value: " << *largest << '\n';
    }

    std::cout << "Number of values: " << values.size() << '\n';
    return 0;
}
