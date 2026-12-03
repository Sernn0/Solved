#include <stdio.h>

int main(void) {
   int h, m;
   int time;

   int h2, m2;

   scanf("%d %d", &h, &m);
   scanf("%d", &time);

   m2 = m + (time % 60);

   if (m2 >= 60){
      m2 = m2 - 60;
      h ++;
   }

   h2 = h + (time / 60);

   if (h2 > 23){
      h2 = h2 - 24;
   }

   printf("%d %d\n", h2, m2);
}