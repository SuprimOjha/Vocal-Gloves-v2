#include <iostream>

void addOne(int& value) {
    ++value;
}

int main() {
    int number = 10;
    int& reference = number;
    int* pointer = &number;

    reference += 5;

    std::cout << "Value through the variable: " << number << '\n';
    std::cout << "Value through the pointer: " << *pointer << '\n';

    addOne(number);
    std::cout << "After calling addOne: " << number << '\n';

    pointer = nullptr;
    if (pointer == nullptr) {
        std::cout << "The pointer does not point to an object now.\n";
    }

    return 0;
}
