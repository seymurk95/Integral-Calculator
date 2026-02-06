#include "integral.h"
#include "tinyexpr.h" // Подключаем скачанную библиотеку
#include <math.h>
#include <stdlib.h>

// Вспомогательная функция для вычисления через tinyexpr
double eval_f(double x, te_expr* expr, double* x_var) {
    *x_var = x; // Подставляем значение в переменную x
    return te_eval(expr);
}

// Измененная функция Чебышева, принимающая скомпилированное выражение
double chebyshev_integral_te(double a, double b, te_expr* expr, double* x_var)
{
    double m = (a + b) / 2.0;
    double d = sqrt(2.0) / 4.0 * (b - a);
    return ((b - a) / 3.0) * (
        eval_f(m - d, expr, x_var) +
        eval_f(m, expr, x_var) +
        eval_f(m + d, expr, x_var)
    );
}

IntegralResult adaptive_integral(double a, double b, const char* formula, double epsilon)
{
    IntegralResult res = {0.0, 0.0, 0.0, 0};
    double x_var;
    te_variable vars[] = {{"x", &x_var}};
    int err;
    
    // Компилируем формулу один раз перед циклом
    te_expr* expr = te_compile(formula, vars, 1, &err);

    if (!expr) {
        return res; // Ошибка в формуле
    }

    double h = 0.000001;
    int s = 7;
    double x = a;

    while (x < b) {
        double integral_old = chebyshev_integral_te(x, x + h, expr, &x_var);
        double integral_new = chebyshev_integral_te(x, x + h / 2, expr, &x_var) + 
                              chebyshev_integral_te(x + h / 2, x + h, expr, &x_var);

        double delta = fabs((integral_new - integral_old) / 63.0);
        double chi = pow(delta / epsilon, 1.0 / s);
        if (chi > 10.0) chi = 10.0;
        if (chi < 0.1) chi = 0.1;

        double hnew = 0.95 * h / chi;

        if (delta < epsilon) {
            res.sum += integral_new;
            res.weighted_error += delta;
            res.guaranteed_error += fabs(delta);
            x += h;
            res.steps++;
        }
        h = hnew;
        if (x + h > b) h = b - x;
    }

    te_free(expr); // Освобождаем память
    return res;
}