int main() {
    int x = 15;
    int y = 0;
    cin >> y;
    if (x > 10) {
        cout << "big";
        x += 1;
    } else {
        cout << "small";
    }
    if (x == 15) {
        cout << "fifteen";
    }
    return 0;
}