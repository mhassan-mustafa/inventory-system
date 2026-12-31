class BusinessRuleError(Exception):
    """
    The request is valid, but the current state of the data forbids it.

    For example: not enough stock, or cancelling an order that was shipped.
    The api_errors decorator turns it into a 409 response.
    """
