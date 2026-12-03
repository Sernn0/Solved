#include <stdio.h>
#include <string.h>

int main(void) {
   char str[1000] = {'\0'};
   int T;

   scanf("%d", &T);

   for(int i = 0; i < T; i ++) {
      scanf("%s", str);

      int size_counter = strlen(str);
      printf("%c%c\n", str[0], str[size_counter - 1]);
   }

   return 0;
}