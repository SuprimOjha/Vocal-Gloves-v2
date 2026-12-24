#include <iostream>
#include <string>

int main() {
    std::string name;
    int age = 17;
    double temperature = 24.5;
    bool isLearning = true;

    std::cout << "What is your name? ";
    std::getline(std::cin, name);

    std::cout << "Hello, " << name << "!\n";
    std::cout << "Age: " << age << '\n';
    std::cout << "Temperature: " << temperature << '\n';
    std::cout << "Learning C++: " << std::boolalpha << isLearning << '\n';

    return 0;
}
