#include <stdio.h>

int main(void) {
   int under_number[10000];
   int n, x;

   scanf("%d %d", &n, &x);

   for(int i = 0; i < n; i ++) {
      scanf("%d", &under_number[i]);
      if (under_number[i] < x) {
         printf("%d ", under_number[i]);
      }
   }
   return 0;
}