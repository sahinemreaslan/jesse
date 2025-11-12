"""
Helper utility functions
"""


def safe_divide(numerator: float, denominator: float, default: float = 0.0) -> float:
    """
    Safely divide two numbers, returning default if denominator is zero

    Args:
        numerator: Numerator
        denominator: Denominator
        default: Default value if denominator is zero

    Returns:
        Result of division or default
    """
    if denominator == 0:
        return default
    return numerator / denominator


def normalize_value(value: float, min_val: float, max_val: float) -> float:
    """
    Normalize value to 0-1 range

    Args:
        value: Value to normalize
        min_val: Minimum value
        max_val: Maximum value

    Returns:
        Normalized value (0-1)
    """
    if max_val == min_val:
        return 0.5
    return (value - min_val) / (max_val - min_val)


def calculate_position_value(qty: float, price: float) -> float:
    """
    Calculate position value

    Args:
        qty: Position quantity
        price: Current price

    Returns:
        Position value in quote currency
    """
    return abs(qty) * price
