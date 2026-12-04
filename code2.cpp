using namespace std;

int add(int a, int b)
{
    return a + b;
}

int subtract(int a, int b)
{
    return a - b;
}

int multiply(int a, int b)
{
    return a * b;
}

int max_value(int a, int b)
{
    if (a > b)
    {
        return a;
    }
    else
    {
        return b;
    }
}

int min_value(int a, int b)
{
    if (a < b)
    {
        return a;
    }
    else
    {
        return b;
    }
}

int factorial(int n)
{
    int result = 1;
    int i = 1;
    while (i <= n)
    {
        result = result * i;
        i = i + 1;
    }
    return result;
}

int sum_range(int n)
{
    int total = 0;
    int i = 1;
    for (i = 1; i <= n; i = i + 1)
    {
        total = total + i;
    }
    return total;
}

int is_even(int n)
{
    if (n % 2 == 0)
    {
        return 1;
    }
    return 0;
}

int main()
{
    int x = 10;
    int y = 25;
    int sum = 0;
    int diff = 0;
    int prod = 0;
    int mx = 0;
    int mn = 0;
    int fact = 0;
    int total = 0;
    int i = 0;

    sum = add(x, y);
    diff = subtract(y, x);
    prod = multiply(x, y);
    mx = max_value(x, y);
    mn = min_value(x, y);
    fact = factorial(5);
    total = sum_range(10);

    cout << "x = ";
    cout << x;
    cout << "y = ";
    cout << y;
    cout << "sum = ";
    cout << sum;
    cout << "diff = ";
    cout << diff;
    cout << "prod = ";
    cout << prod;
    cout << "max = ";
    cout << mx;
    cout << "min = ";
    cout << mn;
    cout << "factorial(5) = ";
    cout << fact;
    cout << "sum_range(10) = ";
    cout << total;

    for (i = 1; i <= 5; i = i + 1)
    {
        if (is_even(i) == 1)
        {
            cout << "even";
        }
        else
        {
            cout << "odd";
        }
    }

    int counter = 0;
    while (counter < 3)
    {
        cout << "counter = ";
        cout << counter;
        counter = counter + 1;
    }

    int a = 7;
    int b = 3;
    int c = 0;

    c = a + b * 2 - 1;
    cout << "c = ";
    cout << c;

    if (a > b && b > 0)
    {
        cout << "a > b and b > 0";
    }

    if (a < b || c > 0)
    {
        cout << "a < b or c > 0";
    }

    return 0;
}