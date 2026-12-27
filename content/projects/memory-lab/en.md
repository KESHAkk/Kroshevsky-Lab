## Two pointers, one allocation

The assignment `q = p` copies an address. Writing via q changes the same block p points to. After `free(p)`, dereferencing q is invalid. Assigning `NULL` to p does not repair q.

Addresses are illustrative. The model assumes a four-byte int and successful allocation. C does not require this particular stack and heap layout.
