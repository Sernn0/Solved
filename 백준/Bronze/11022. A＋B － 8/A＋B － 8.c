#include <stdio.h>

int main(void) {
   int times, a, b;

   scanf("%d", &times);

   for(int i = 1; i <= times; i ++) {
      scanf("%d %d", &a, &b);
      printf("Case #%d: %d + %d = %d\n", i, a, b, a + b);
   }
}