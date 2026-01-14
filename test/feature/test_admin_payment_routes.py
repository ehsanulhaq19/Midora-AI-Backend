import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from app.main import app
from app.core.database import get_db
from app.models.payment import Payment, PaymentStatus, PaymentMethod, PaymentProvider
from app.models.user import User, USER_TYPE_ADMIN
from app.services.auth_service import AuthService
from app.services.uuid_service import uuid_service
import uuid


client = TestClient(app)


@pytest.fixture
def test_admin_user(db: Session):
    """
    Create a test admin user for authentication.
    """
    from app.repositories.user_repository import UserRepository
    
    user_repo = UserRepository(db)
    
    existing_user = user_repo.get_user_by_email("admin@test.com")
    if existing_user:
        return existing_user
    
    user_data = {
        "email": "admin@test.com",
        "password": "TestPassword123!",
        "first_name": "Admin",
        "last_name": "Test",
        "user_type": USER_TYPE_ADMIN,
        "language": "en"
    }
    
    user = user_repo.create_user_with_data(user_data)
    user.is_verified = True
    db.commit()
    db.refresh(user)
    return user


@pytest.fixture
def admin_token(test_admin_user, db: Session):
    """
    Generate admin authentication token.
    """
    auth_service = AuthService(db)
    token = auth_service.create_access_token(
        data={
            "sub": test_admin_user.email,
            "user_id": test_admin_user.id,
            "role": USER_TYPE_ADMIN
        }
    )
    return token


@pytest.fixture
def sample_payments(db: Session, test_admin_user):
    """
    Create sample payments for testing.
    """
    payments = []
    
    payment_data = [
        {
            "user_id": test_admin_user.id,
            "subscription_id": 1,
            "amount": 99.99,
            "status": PaymentStatus.SUCCEEDED,
            "payment_method": PaymentMethod.CARD,
            "provider_type": PaymentProvider.STRIPE,
            "provider_invoice_id": "inv_001"
        },
        {
            "user_id": test_admin_user.id,
            "subscription_id": 2,
            "amount": 49.99,
            "status": PaymentStatus.PENDING,
            "payment_method": PaymentMethod.PAYPAL,
            "provider_type": PaymentProvider.PAYPAL,
            "provider_invoice_id": "inv_002"
        },
        {
            "user_id": test_admin_user.id,
            "subscription_id": 3,
            "amount": 199.99,
            "status": PaymentStatus.FAILED,
            "payment_method": PaymentMethod.CARD,
            "provider_type": PaymentProvider.STRIPE,
            "provider_invoice_id": "inv_003"
        }
    ]
    
    for data in payment_data:
        payment = Payment(**data)
        db.add(payment)
        payments.append(payment)
    
    db.commit()
    
    for payment in payments:
        db.refresh(payment)
    
    return payments


class TestAdminPaymentRoutes:
    """
    Feature tests for admin payment routes.
    """
    
    def test_get_payments_success(self, admin_token, sample_payments):
        """
        Test successful retrieval of payments with admin token.
        """
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        response = client.get(
            "/api/v1/admin/payments",
            headers=headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "data" in data
        assert "items" in data["data"]
        assert "total" in data["data"]
        assert "page" in data["data"]
        assert "per_page" in data["data"]
        assert "total_pages" in data["data"]
        assert data["data"]["total"] >= 3

    def test_get_payments_without_authentication(self, sample_payments):
        """
        Test that unauthenticated requests are rejected.
        """
        response = client.get("/api/v1/admin/payments")
        
        assert response.status_code in [401, 403]

    def test_get_payments_with_status_filter(self, admin_token, sample_payments):
        """
        Test retrieval with status filter.
        """
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        response = client.get(
            "/api/v1/admin/payments?status=succeeded",
            headers=headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        
        for payment in data["data"]["items"]:
            assert payment["status"] == "succeeded"

    def test_get_payments_with_payment_method_filter(self, admin_token, sample_payments):
        """
        Test retrieval with payment method filter.
        """
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        response = client.get(
            "/api/v1/admin/payments?payment_method=card",
            headers=headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        
        for payment in data["data"]["items"]:
            assert payment["payment_method"] == "card"

    def test_get_payments_with_invalid_status_filter(self, admin_token, sample_payments):
        """
        Test retrieval with invalid status filter.
        """
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        response = client.get(
            "/api/v1/admin/payments?status=invalid_status",
            headers=headers
        )
        
        assert response.status_code in [400, 422]

    def test_get_payments_with_invalid_payment_method_filter(self, admin_token, sample_payments):
        """
        Test retrieval with invalid payment method filter.
        """
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        response = client.get(
            "/api/v1/admin/payments?payment_method=invalid_method",
            headers=headers
        )
        
        assert response.status_code in [400, 422]

    def test_get_payments_with_date_range_filter(self, admin_token, sample_payments):
        """
        Test retrieval with date range filter.
        """
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        start_date = (datetime.now() - timedelta(days=1)).isoformat()
        end_date = (datetime.now() + timedelta(days=1)).isoformat()
        
        response = client.get(
            f"/api/v1/admin/payments?start_date={start_date}&end_date={end_date}",
            headers=headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True

    def test_get_payments_with_invalid_date_format(self, admin_token, sample_payments):
        """
        Test retrieval with invalid date format.
        """
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        response = client.get(
            "/api/v1/admin/payments?start_date=invalid_date",
            headers=headers
        )
        
        assert response.status_code in [400, 422]

    def test_get_payments_pagination(self, admin_token, sample_payments):
        """
        Test pagination works correctly.
        """
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        response = client.get(
            "/api/v1/admin/payments?page=1&per_page=2",
            headers=headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data"]["page"] == 1
        assert data["data"]["per_page"] == 2
        assert len(data["data"]["items"]) <= 2

    def test_get_payments_max_per_page(self, admin_token, sample_payments):
        """
        Test that per_page is capped at 100.
        """
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        response = client.get(
            "/api/v1/admin/payments?per_page=200",
            headers=headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["data"]["per_page"] <= 100

    def test_get_payments_with_user_id_filter(self, admin_token, test_admin_user, sample_payments):
        """
        Test retrieval with user ID filter.
        """
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        response = client.get(
            f"/api/v1/admin/payments?user_id={test_admin_user.id}",
            headers=headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        
        for payment in data["data"]["items"]:
            assert payment["user_id"] == test_admin_user.id

    def test_get_payments_combined_filters(self, admin_token, sample_payments):
        """
        Test retrieval with multiple filters combined.
        """
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        response = client.get(
            "/api/v1/admin/payments?status=succeeded&payment_method=card&page=1&per_page=10",
            headers=headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True

