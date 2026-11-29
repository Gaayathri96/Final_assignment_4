"""Application errors rendered as {"error": CODE, "message": "..."}."""


class AppError(Exception):
    def __init__(self, status_code: int, code: str, message: str):
        self.status_code = status_code
        self.code = code
        self.message = message
        super().__init__(message)


class NotFoundError(AppError):
    def __init__(self, resource: str):
        super().__init__(404, "NOT_FOUND", f"{resource} not found")


class SlotTakenError(AppError):
    def __init__(self):
        super().__init__(409, "SLOT_TAKEN", "This slot was just booked. Please pick another time.")


class InvalidSlotError(AppError):
    def __init__(self, message: str):
        super().__init__(422, "INVALID_SLOT", message)
