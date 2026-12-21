from fastapi import APIRouter

from app.api.dependencies import CurrentUser, UserServiceDep
from app.schemas.user import UserRead, UserUpdate

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=UserRead, summary="Return the current user's profile")
def get_my_profile(current_user: CurrentUser) -> UserRead:
    return UserRead.model_validate(current_user)


@router.patch(
    "/me", response_model=UserRead, summary="Update the current user's profile"
)
def update_my_profile(
    payload: UserUpdate,
    current_user: CurrentUser,
    service: UserServiceDep,
) -> UserRead:
    user = service.update_me(current_user, payload)
    return UserRead.model_validate(user)
