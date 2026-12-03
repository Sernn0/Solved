#include <stdio.h>

int main(void) {
   int size;

   scanf("%d", &size);

   for(int i = 0; i < size; i ++) {
      for(int k = 1; k < size - i; k ++) {
         printf(" ");
      }
      for(int j = 0; j <= i; j ++) {
         printf("*");
      }
      printf("\n");
   }
}