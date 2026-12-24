#include <iostream>

int add(int first, int second) {
    return first + second;
}

void printMessage() {
    std::cout << "Functions help us reuse code.\n";
}

int main() {
    printMessage();

    const int result = add(12, 8);
    std::cout << "12 + 8 = " << result << '\n';

    return 0;
}
