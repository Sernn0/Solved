#include <stdio.h>

int main(void) {
   int total_prize;
   int total_count;
   int prize, count;
   int prize_calculator = 0;

   scanf("%d", &total_prize);
   scanf("%d", &total_count);

   for(int i = 0; i < total_count; i ++) {
      scanf("%d %d", &prize, &count);
      prize_calculator += prize * count;
   }

   if (prize_calculator == total_prize) {
      printf("Yes");
   }
   else printf("No");
}