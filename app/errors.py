class Problem(Exception):
    def __init__(self, status=404, message="요청한 페이지를 찾을 수 없습니다."):
        self.status = status
        self.message = message


class LoginRequired(Exception):
    pass
