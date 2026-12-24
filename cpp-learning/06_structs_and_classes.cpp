#include <iostream>
#include <string>

struct SensorReading {
    std::string sensorName;
    double value;
};

class Counter {
public:
    void increment() {
        ++count;
    }

    int getValue() const {
        return count;
    }

private:
    int count = 0;
};

int main() {
    SensorReading reading{"Example sensor", 23.7};
    std::cout << reading.sensorName << ": " << reading.value << '\n';

    Counter counter;
    counter.increment();
    counter.increment();
    std::cout << "Counter: " << counter.getValue() << '\n';

    return 0;
}
