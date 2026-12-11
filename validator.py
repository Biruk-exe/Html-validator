import sys

VOID_TAGS = ["br", "hr", "img", "meta", "link", "input"]

class Stack:
    def __init__(self):
        self.items = []
    def push(self, item):
        self.items.append(item)
    def pop(self):
        return self.items.pop()
    def peek(self):
        return self.items[-1]
    def is_empty(self):
        return len(self.items) == 0

def is_name(name):
    if name == "" or not name[0].isalpha():
        return False
    for c in name:
        if not c.isalnum() and c != "-":
            return False
    return True

def find_tag_end(text, start):
    quote = ""
    for i in range(start + 1, len(text)):
        c = text[i]
        if quote != "":
            if c == quote:
                quote = ""
        elif c == '"' or c == "'":
            quote = c
        elif c == ">":
            return i
        elif c == "<":
            return -1
    return -1

def skip_spaces(s, i):
    while i < len(s) and s[i].isspace():
        i += 1
    return i

def check_attributes(s):
    i = 0
    while i < len(s):
        if not s[i].isspace():
            return False
        i = skip_spaces(s, i)
        if i == len(s):
            break
        start = i
        while i < len(s) and not s[i].isspace() and s[i] not in "=\"'/":
            i += 1
        if i == start:
            return False
        j = skip_spaces(s, i)
        if j < len(s) and s[j] == "=":
            j = skip_spaces(s, j + 1)
            # value must be in quotes
            if j == len(s) or s[j] not in "\"'":
                return False
            end = s.find(s[j], j + 1)
            if end == -1:
                return False
            i = end + 1
    return True

def tokenize(text):
    tokens = []
    i = 0
    line = 1
    while i < len(text):
        if text[i] != "<":
            end = text.find("<", i)
            if end == -1:
                end = len(text)
            part = text[i:end]
            if part.strip() != "":
                spaces = len(part) - len(part.lstrip())
                text_line = line + part[:spaces].count("\n")
                tokens.append(("text", part, text_line))
        elif text.startswith("<!--", i):
            end = text.find("-->", i + 4)
            if end == -1:
                tokens.append(("error", "Unfinished comment", line))
                break
            end += 3
        else:
            next_char = text[i + 1:i + 2]
            if not next_char.isalpha() and next_char != "/" and next_char != "!":
                tokens.append(("error", "Invalid '<' (use &lt; in text)", line))
                break
            close = find_tag_end(text, i)
            if close == -1:
                tokens.append(("error", "Unfinished tag", line))
                break
            inside = text[i + 1:close]
            end = close + 1
            if next_char == "!":
                words = inside.lower().split()
                if words != ["!doctype", "html"]:
                    tokens.append(("error", "Invalid doctype or comment", line))
                    break
                tokens.append(("doctype", "", line))
            elif next_char == "/":
                name = inside[1:].rstrip().lower()
                if not is_name(name):
                    tokens.append(("error", "Malformed closing tag", line))
                    break
                tokens.append(("close", name, line))
            else:
                self_closing = inside.endswith("/")
                if self_closing:
                    inside = inside[:-1]
                n = 0
                while n < len(inside) and (inside[n].isalnum() or inside[n] == "-"):
                    n += 1
                name = inside[:n].lower()
                if not check_attributes(inside[n:]):
                    tokens.append(("error", "Malformed tag <" + name + ">", line))
                    break
                if self_closing and name not in VOID_TAGS:
                    message = "<" + name + "> is not a void element, it cannot end with />"
                    tokens.append(("error", message, line))
                    break
                tokens.append(("open", name, line))
        line += text[i:end].count("\n")
        i = end
    return tokens

def validate(tokens):
    stack = Stack()
    has_doctype = False
    has_html = False
    has_head = False
    has_body = False
    for kind, value, line in tokens:
        error = "Line " + str(line) + ": "
        parent = ""
        if not stack.is_empty():
            parent = stack.peek()[0]
        if kind == "error":
            return error + value
        elif kind == "doctype":
            if has_doctype:
                return error + "Only one doctype is allowed"
            has_doctype = True
        elif kind == "text":
            if parent == "" or parent == "html" or parent == "head":
                return error + "Text is not allowed here"
        elif kind == "open":
            if parent == "":
                if value != "html" or has_html:
                    return error + "<" + value + "> is not allowed outside the single <html> root"
                if not has_doctype:
                    return error + "Missing <!DOCTYPE html> before <html>"
                has_html = True
            elif parent == "html":
                if value == "head" and not has_head:
                    has_head = True
                elif value == "body" and has_head and not has_body:
                    has_body = True
                else:
                    return error + "<html> must contain only <head> then <body>, found <" + value + ">"
            elif value == "html" or value == "head" or value == "body":
                return error + "<" + value + "> is in the wrong place"
            if value not in VOID_TAGS:
                stack.push((value, line))
        elif kind == "close":
            if value in VOID_TAGS:
                return error + "<" + value + "> is a void element and cannot have a closing tag"
            if parent == "":
                return error + "Found </" + value + "> but no tag is open"
            if parent != value:
                opened = str(stack.peek()[1])
                return error + "Expected </" + parent + ">, found </" + value + "> (<" + parent + "> opened on line " + opened + ")"
            if value == "html" and not has_body:
                return error + "<html> must have both <head> and <body>"
            stack.pop()
    if not stack.is_empty():
        name, line = stack.peek()
        return "Line " + str(line) + ": <" + name + "> was never closed"
    if not has_doctype:
        return "Line 1: Missing <!DOCTYPE html>"
    if not has_html:
        return "Line 1: Missing <html> element"
    return None

def main():
    if len(sys.argv) != 2:
        print("Usage: python validator.py file.html")
        return
    path = sys.argv[1]
    if not path.lower().endswith(".html"):
        print("Error: please give a .html file")
        return
    try:
        with open(path, "r", encoding="utf-8-sig") as f:
            text = f.read()
    except (OSError, UnicodeDecodeError) as e:
        print("Error: could not read the file:", e)
        return
    result = validate(tokenize(text))
    if result is None:
        print("Valid HTML under the assignment rules")
    else:
        print(result)

main()