#include <stdio.h>

int main(void) {
   int times;

   scanf("%d", &times);

   for(int i = 0; i < times; i ++) {
      if(i % 4 == 0){
         printf("long ");
      }
   }
   printf("int");
}