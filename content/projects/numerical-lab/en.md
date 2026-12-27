## Reading the line

Bisection tests the midpoint and keeps the half with a sign change. After k steps the interval is 2ᵏ times shorter.

Newton follows a tangent to the x-axis using `x − f(x)/f′(x)`. The secant method uses the last two points instead of a derivative.

The initial intervals are presets. The stopping threshold |f(x)| < 10⁻⁸ measures residual, which can differ from the error in x.
