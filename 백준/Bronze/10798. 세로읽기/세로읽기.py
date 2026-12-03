iv = []

for _ in range(5):
    iv.append(input())

lengths = [len(i) for i in iv]
ml = max(lengths)

new_str = ""
for i in range(ml):
    for j in range(5):
        if len(iv[j]) <= i:
            continue

        new_str += iv[j][i]

print(new_str)
