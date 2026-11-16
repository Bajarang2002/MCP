
import math
from fastmcp import FastMCP

# Initialize FastMCP server
mcp = FastMCP("Math Operations Server")


# 1. Addition
@mcp.tool()
def add(a: float, b: float) -> float:
    """Add two numbers."""
    return a + b


# 2. Subtraction
@mcp.tool()
def subtract(a: float, b: float) -> float:
    """Subtract the second number from the first number."""
    return a - b


# 3. Multiplication
@mcp.tool()
def multiply(a: float, b: float) -> float:
    """Multiply two numbers."""
    return a * b


# 4. Division
@mcp.tool()
def divide(a: float, b: float) -> float:
    """Divide the first number by the second number."""
    if b == 0:
        raise ValueError("Division by zero is not allowed.")
    return a / b


# 5. Modulus
@mcp.tool()
def modulus(a: float, b: float) -> float:
    """Return the remainder after division."""
    if b == 0:
        raise ValueError("Modulus by zero is not allowed.")
    return a % b


# 6. Floor Division
@mcp.tool()
def floor_division(a: float, b: float) -> float:
    """Perform floor division between two numbers."""
    if b == 0:
        raise ValueError("Floor division by zero is not allowed.")
    return a // b


# 7. Power
@mcp.tool()
def power(base: float, exponent: float) -> float:
    """Calculate a number raised to a given power."""
    return base ** exponent


# 8. Square Root
@mcp.tool()
def square_root(number: float) -> float:
    """Calculate the square root of a number."""
    if number < 0:
        raise ValueError("Cannot calculate square root of a negative number.")
    return math.sqrt(number)


# 9. Percentage
@mcp.tool()
def percentage(number: float, percent: float) -> float:
    """Calculate a percentage of a given number."""
    return (number * percent) / 100


# 10. Average
@mcp.tool()
def average(numbers: list[float]) -> float:
    """Calculate the average of a list of numbers."""
    if not numbers:
        raise ValueError("Please provide at least one number.")
    return sum(numbers) / len(numbers)


# Run MCP server
if __name__ == "__main__":
    mcp.run()
