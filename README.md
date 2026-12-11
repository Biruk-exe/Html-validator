# Html-validator
This program checks if an HTML file follows the rules of the assignment.

How to run:
python validator.py yourfile.html

If the file is correct it prints:
Valid HTML under the assignment rules

If not, it prints the first problem and the line number, for example:
Line 8: Expected </em>, found </p>

How it works:
First the program reads the file and breaks it into tokens (text, opening tags,
closing tags and doctype). Comments are skipped.

Then it goes through the tokens one by one. When there is an opening tag it is
pushed on the stack. When there is a closing tag it must match the tag on top of
the stack, then it is popped. If something is still on the stack at the end,
that tag was never closed.

It also checks that there is a doctype, one html tag, and inside it head and
then body.

Note: attributes without a value (like disabled) are accepted, but values
without quotes are not.
