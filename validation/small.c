#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
static uint32_t words[256],q[2048],data[8][2304];
__attribute__((noinline)) static uint32_t lookup(uint32_t n) {
 uint32_t sum=0;
 while(n) {
  uint32_t i=2*(n&1023),p=q[i],k=q[i+1],v;
  do {
   v=words[p>>2];
   if (v==k || (RING && !v)) break;
   p+=4;
   if(RING)p&=1023;
  } while(p!=(RING?0:1024));
  sum+=p+v;
  --n;
 }
 return sum;
}
int main(int argc,char **argv) {
 if(argc!=2 || fread(data,4,18432,stdin)!=18432) return 2;
 uint32_t sum=0;
 for (unsigned r=0;r<strtoul(argv[1],0,0);r++) for(unsigned j=0;j<8;j++){
   memcpy(words,data[j],1024);
   for(unsigned i=0;i<1024;i+=N){ memcpy(q+2,data[j]+256+2*i,8*N);
   sum=sum*33+lookup(N);}
 }
 printf("%u\n",sum);
}
