#include <stdio.h>

int main(void) {
   int arr[9];
   int max = 0;
   int remind;

   for(int i = 0; i < 9; i ++) {
      scanf("%d", &arr[i]);
      if(arr[i] > max) {
         max = arr[i];
         remind = i;
      }
   }

   printf("%d\n", max);
   printf("%d", remind + 1);

   return 0;
}