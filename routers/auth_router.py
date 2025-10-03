from fastapi import APIRouter, Depends,HTTPException
from sqlalchemy.sql.functions import user

from auth import hash_password, verify_password, create_access_token
from schemas import UserOut, UserRegister, TokenOut, UserLogin
from models import User,Role
from sqlalchemy.orm import declarative_base,relationship,sessionmaker,Session
from deps import get_db, get_current_user

router=APIRouter(prefix="/api/auth",tags=["auth"])

@router.post('/register',response_model=UserOut,status_code=201)
def register(payload:UserRegister,db:Session=Depends(get_db)):
    exists=db.query(User).filter(User.email==payload.email).first()
    if exists:
        raise HTTPException(status_code=400,detail="Email already registered")
    user=User(email=str(payload.email),password_hash=hash_password(payload.password),role=payload.role or Role.user)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user

@router.post('/login',response_model=TokenOut,status_code=200)
def login(payload: UserLogin, db: Session = Depends(get_db)):
    # 1. Fetch user by email
    user = db.query(User).filter(User.email == payload.email).first()

    # 2. Verify password + account active
    if not user or not verify_password(payload.password, user.password_hash) or not user.is_active:
        raise HTTPException(status_code=401, detail="Incorrect email or password")

    # 3. Generate JWT token with user email and role
    token = create_access_token(sub=user.email, role=user.role.value)

    # 4. Return token to client
    return {"access_token": token, "token_type": "bearer"}
@router.get("/me",response_model=UserOut,status_code=200)
def me(current:User = Depends(get_current_user)):
    return current