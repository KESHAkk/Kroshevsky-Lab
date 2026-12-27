## Why a hidden layer?

Opposite corners of XOR share a label. No straight line separates the two classes. The network has two inputs, four tanh units and a sigmoid output.

Each epoch computes the mean binary cross-entropy over four samples and updates weights by gradient descent. Colour encodes the output. Four points leave many possible boundaries between them.
