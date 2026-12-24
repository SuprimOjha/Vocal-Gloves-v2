#include <iostream>
#include <string>

int main() {
    int readings[4] = {18, 21, 19, 23};
    int total = 0;

    for (int index = 0; index < 4; ++index) {
        total += readings[index];
        std::cout << "Reading " << index << ": " << readings[index] << '\n';
    }

    const double average = total / 4.0;
    std::cout << "Average: " << average << '\n';

    std::string project = "Vocal Gloves";
    std::cout << "Project name: " << project << '\n';
    std::cout << "Number of characters: " << project.size() << '\n';

    return 0;
}
