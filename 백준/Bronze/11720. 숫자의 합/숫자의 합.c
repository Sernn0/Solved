#include <stdio.h>
#include <string.h>

int main(void) {
   char str[100];
   int N;
   int sum_all = 0;

   scanf("%d", &N);
   scanf("%s", str);
   for(int i = 0; i < N; i ++) {
      sum_all += str[i] - '0';
   }
   printf("%d", sum_all);

   return 0;
}