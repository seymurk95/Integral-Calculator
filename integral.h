#ifndef INTEGRAL_H
#define INTEGRAL_H

typedef struct {
    double sum;
    double weighted_error;
    double guaranteed_error;
    int steps;
} IntegralResult;

// Теперь принимаем const char* вместо указателя на функцию
IntegralResult adaptive_integral(double a, double b, const char* formula, double epsilon);

#endif