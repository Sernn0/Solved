N = int(input())

word_list = [input() for _ in range(N)]
group_word = 0

for current_word in word_list:
    buffer = current_word[0]

    is_exist = False
    for i in range(1, len(current_word)):
        # 현재 글자가 이전 글자와 다른가?
        if (current_word[i] != current_word[i-1]):
            # 다르면서, 이전에 등장했는가? -> break
            for j in range(0, len(buffer)):
                if (buffer[j] == current_word[i]):
                    is_exist = True
                    break
            # 다르면서, 이전에 등장하지 않았는가? -> buffer에 추가
            if is_exist:
                break
            buffer += current_word[i]
    if not is_exist:
        group_word += 1

print(group_word)
