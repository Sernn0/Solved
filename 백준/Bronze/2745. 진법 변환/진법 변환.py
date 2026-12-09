N, B = input().split()
B = int(B)

num_set = set("1234567890")

result = 0
for i in range(len(N)):
    if (N[i] not in num_set):
        result += (ord(N[i])-55)* B**(len(N)-i-1)
    else:
        result += int(N[i])* B**(len(N)-i-1)

print(result)