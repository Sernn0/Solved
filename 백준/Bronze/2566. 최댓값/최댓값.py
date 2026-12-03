vi = []
for _ in range(9):
    vi.append([int(v) for v in input().split()])
   
num = []
for i in range(9):
    num.append(max(vi[i]))
    
mx = max(num)
row = num.index(mx)
col = vi[row].index(mx)

print(f"{mx}\n{row+1} {col+1}")