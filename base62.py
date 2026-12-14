ALPHABET = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"

def encode(number):
    if number == 0:
        return "0"

    if number < 0:
        raise ValueError("Negative number")

    result = ""

    while number > 0:
        number, remainder = divmod(number, 62)
        result = ALPHABET[remainder] + result

    return result

def decode(code):
    result = 0

    for char in code:
        result = result * 62 + ALPHABET.index(char)

    return result

if __name__ == "__main__":
    print(encode(12345))
    print(decode("3d7"))