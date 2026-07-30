from fastmcp import FastMCP
import random

mcp = FastMCP(name = " FastMCP Demo server")

@mcp.tool
def add_numbers(a:float,b:float)-> float:
    """Addition of two number"""
    return a+b

@mcp.tool
def roll_dice(n_dice:int=1)-> list[int]:
    """Roll the 6 sided dice and get the result"""
    return [random.randint(1,6) for _ in range(n_dice)]

if __name__ == "__main__":
    mcp.run()

