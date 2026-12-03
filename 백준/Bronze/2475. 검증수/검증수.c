#include <stdio.h>

int main(void) {
   int a, b, c, d, e;
   int code;

   scanf("%d %d %d %d %d", &a, &b, &c ,&d, &e);

   code = (a*a + b*b + c*c + d*d + e*e) % 10;

   printf("%d\n", code);
}