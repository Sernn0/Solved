#define _CRT_SECURE_NO_WARNINGS

#include <stdio.h>

int main(void) {
   int num1, num2;
   int a, b, c;
   int d, e, f;

   scanf("%d", &num1);
   scanf("%d", &num2);

   a = num2 / 100;
   b = (num2 % 100) / 10;
   c = (num2 % 100) % 10;

   printf("%d\n", num1 * c);
   printf("%d\n", num1 * b);
   printf("%d\n", num1 * a);

   d = num1 * c;
   e = (num1 * b) * 10;
   f = (num1 * a) * 100;

   printf("%d\n", d + e + f);
}