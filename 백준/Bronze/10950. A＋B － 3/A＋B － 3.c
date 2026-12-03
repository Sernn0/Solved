#include <stdio.h>

int main(void) {
   int times;
   int a, b;

   scanf("%d", &times);

   for(int i = 0; i < times; i ++) {
      scanf("%d %d", &a, &b);
      printf("%d\n", a + b);
   }
}