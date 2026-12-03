N = 100
S = 10

grid = [[0] * N for _ in range(N)]
size = 0

times = int(input())

for _ in range(times):
    x, y = [int(n) for n in input().split()]
    for i in range(x, x+S):
        for j in range(y, y+S):
            grid[i][j] = 1

for a in range(N):
    for b in range(N):
        if grid[a][b] != 0:
            size += 1

print(size)