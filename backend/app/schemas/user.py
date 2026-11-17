from pydantic import BaseModel, ConfigDict, Field


class UserRegisterRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=100, description="Tên đăng nhập")
    password: str = Field(..., min_length=6, max_length=128, description="Mật khẩu")
    initial_balance: float = Field(default=0.0, ge=0.0, description="Số dư khởi tạo ban đầu")


class UserLoginRequest(BaseModel):
    username: str = Field(..., description="Tên đăng nhập")
    password: str = Field(..., description="Mật khẩu")


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: int
    username: str
    balance: float


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserResponse


class TopUpRequest(BaseModel):
    amount: float = Field(..., gt=0, description="Số tiền nạp vào ví (VNĐ)")


class PasswordChangeRequest(BaseModel):
    current_password: str = Field(..., description="Mật khẩu hiện tại")
    new_password: str = Field(..., min_length=6, max_length=128, description="Mật khẩu mới")
