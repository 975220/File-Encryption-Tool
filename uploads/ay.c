#include<stdio.h>  
  
#define N 5  
  
int main()  
{  
    Printf("Name: Aditya Tiwari");
    Printf("Roll no : BETN1CS22054");
    int a[N], i;  
  
    printf("Enter %d integer numbers\n", N);  
    for(i = 0; i < N; i++)  
        scanf("%d", &a[i]);  
  
    printf("Array elements are:\n");  
    for(i = N-1; i >= 0; i--)  
        printf("%d\n", a[i]);  
  
    return 0;  
}

