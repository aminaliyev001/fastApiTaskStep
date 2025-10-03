import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from sqlalchemy.orm import Session
from main import app
from database import Base
from deps import get_db
from models import User,Role
from auth import hash_password
from database import Base, engine, SessionLocal


TEST_ENGINE=create_engine('sqlite:///./fastapi_books.db',
                          connect_args={'check_same_thread': False},
                          poolclass=StaticPool)

TestingSessionLocal = sessionmaker(autocommit=False,autoflush=False,bind=TEST_ENGINE)

Base.metadata.create_all(bind=TEST_ENGINE)
Base.metadata.drop_all(bind=engine)
Base.metadata.create_all(bind=engine)

def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

@pytest.fixture
def client():
    return TestClient(app)

def create_user(db,email:str,password:str,role:Role=Role.user,active:bool=True):
    u=User(
        email=email.lower(),
        password_hash=hash_password(password),
        role=role,
        is_active=active
    )

    db.add(u)
    db.commit()
    db.refresh(u)
    return u

@pytest.fixture
def db_session():
    Base.metadata.drop_all(bind=engine)   
    Base.metadata.create_all(bind=engine)
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
# @pytest.fixture
# def admin_user(db_session: Session):
#     return create_user(db_session, "admin@gmail.com", "admin123", role=Role.admin)

# @pytest.fixture
# def normal_user(db_session: Session):
#     return create_user(db_session, "normal@gmail.com", "user123", role=Role.user)    

@pytest.fixture(scope="function")
def seed_users(db_session: Session):
    db_session.query(User).delete()
    db_session.commit()

    admin = User(
        email="admin@gmail.com",
        password_hash=hash_password("admin123"),
        role=Role.admin,
        is_active=True
    )
    normal = User(
        email="normal@gmail.com",
        password_hash=hash_password("normal123"),
        role=Role.user,
        is_active=True
    )
    db_session.add_all([admin, normal])
    db_session.commit()
    return {"admin": admin, "normal": normal}

@pytest.fixture
def admin_user(seed_users):
    return seed_users["admin"]

@pytest.fixture
def normal_user(seed_users):
    return seed_users["normal"]
    
def login_and_get_token(client:TestClient,email:str,password:str)-> str:
    resp=client.post("/api/auth/login",json={"email":email,"password":password})
    assert resp.status_code==200,resp.text
    return resp.json()["access_token"]