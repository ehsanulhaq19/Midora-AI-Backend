import pytest
from unittest.mock import Mock, patch
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from app.services.payment_service import PaymentService
from app.schemas.payment import PaymentResponse
from app.models.payment import Payment, PaymentStatus, PaymentMethod, PaymentProvider
from app.constants.error_types import ERROR_PAYMENT_FAILED, ERROR_INVALID_PARAMETER
import uuid


class TestPaymentService:
    """
    Unit tests for PaymentService with filtering and pagination capabilities.
    """
    
    @pytest.fixture
    def mock_db(self):
        """
        Mock database session.
        """
        return Mock(spec=Session)
    
    @pytest.fixture
    def mock_repository(self):
        """
        Mock payment repository.
        """
        return Mock()
    
    @pytest.fixture
    def service(self, mock_db, mock_repository):
        """
        PaymentService instance with mocked dependencies.
        """
        with patch('app.services.payment_service.PaymentRepository', return_value=mock_repository):
            service = PaymentService(mock_db)
            return service
    
    @pytest.fixture
    def sample_payment_model(self):
        """
        Sample payment model instance.
        """
        payment = Payment(
            user_id=1,
            subscription_id=1,
            amount=99.99,
            currency="USD",
            status=PaymentStatus.SUCCEEDED,
            payment_method=PaymentMethod.CARD,
            provider_type=PaymentProvider.STRIPE,
            payment_provider_invoice_id="inv_123456",
            discount_applied=10.00,
            provider_subscription_id="sub_123456",
            provider_status="active"
        )
        payment.id = 1
        payment.uuid = str(uuid.uuid4())
        payment.encoded_uuid = "encoded_uuid_123"
        payment.created_at = datetime.now()
        payment.updated_at = datetime.now()
        return payment
    
    @pytest.fixture
    def sample_payment_list(self):
        """
        Sample list of payment models.
        """
        payments = []
        statuses = [PaymentStatus.SUCCEEDED, PaymentStatus.PENDING, PaymentStatus.FAILED]
        methods = [PaymentMethod.CARD, PaymentMethod.PAYPAL, PaymentMethod.CARD]
        
        for i in range(3):
            payment = Payment(
                user_id=i+1,
                subscription_id=i+1,
                amount=99.99 + i*10,
                currency="USD",
                status=statuses[i],
                payment_method=methods[i],
                provider_type=PaymentProvider.STRIPE,
                payment_provider_invoice_id=f"inv_{i}_123456",
                discount_applied=10.00 if i % 2 == 0 else None,
                provider_subscription_id=f"sub_{i}_123456",
                provider_status="active" if statuses[i] == PaymentStatus.SUCCEEDED else "pending"
            )
            payment.id = i+1
            payment.uuid = str(uuid.uuid4())
            payment.encoded_uuid = f"encoded_uuid_{i}"
            payment.created_at = datetime.now() - timedelta(days=i)
            payment.updated_at = datetime.now() - timedelta(days=i)
            payments.append(payment)
        
        return payments

    def test_get_payment_by_uuid_success(self, service, mock_repository, sample_payment_model):
        """
        Test successful retrieval of payment by encoded UUID.
        """
        encoded_uuid = "encoded_test_uuid"
        decoded_uuid = str(uuid.uuid4())
        
        with patch('app.services.payment_service.uuid_service.decode_uuid', return_value=decoded_uuid):
            mock_repository.get_payment_by_uuid.return_value = sample_payment_model
            
            result = service.get_payment_by_uuid(encoded_uuid)
            
            assert result["success"] is True
            assert isinstance(result["data"], PaymentResponse)
            mock_repository.get_payment_by_uuid.assert_called_once_with(decoded_uuid)

    def test_get_payment_by_uuid_invalid_encoded_uuid(self, service, mock_repository):
        """
        Test retrieval with invalid encoded UUID.
        """
        encoded_uuid = "invalid_uuid"
        
        with patch('app.services.payment_service.uuid_service.decode_uuid', return_value=None):
            result = service.get_payment_by_uuid(encoded_uuid)
            
            assert result["success"] is False
            assert result["error_type"] == "INVALID_ENCODED_UUID"

    def test_get_payment_by_uuid_not_found(self, service, mock_repository):
        """
        Test retrieval when payment does not exist.
        """
        encoded_uuid = "encoded_test_uuid"
        decoded_uuid = str(uuid.uuid4())
        
        with patch('app.services.payment_service.uuid_service.decode_uuid', return_value=decoded_uuid):
            mock_repository.get_payment_by_uuid.return_value = None
            
            result = service.get_payment_by_uuid(encoded_uuid)
            
            assert result["success"] is False
            assert result["error_type"] == ERROR_PAYMENT_FAILED

    def test_get_payments_with_filters_success(self, service, mock_repository, sample_payment_list):
        """
        Test successful retrieval of payments with filters.
        """
        skip = 0
        limit = 20
        status = "succeeded"
        payment_method = "card"
        
        mock_repository.get_payments_with_filters.return_value = (sample_payment_list, 3)
        
        result = service.get_payments_with_filters(
            skip=skip,
            limit=limit,
            status=status,
            payment_method=payment_method
        )
        
        assert result["success"] is True
        assert "data" in result
        assert "items" in result["data"]
        assert "total" in result["data"]
        assert "page" in result["data"]
        assert "per_page" in result["data"]
        assert "total_pages" in result["data"]
        assert result["data"]["total"] == 3
        assert result["data"]["page"] == 1
        assert result["data"]["per_page"] == limit

    def test_get_payments_with_filters_limit_exceeded(self, service, mock_repository, sample_payment_list):
        """
        Test that limit is capped at 100.
        """
        skip = 0
        limit = 200
        
        mock_repository.get_payments_with_filters.return_value = (sample_payment_list[:20], 3)
        
        result = service.get_payments_with_filters(skip=skip, limit=limit)
        
        assert result["success"] is True
        mock_repository.get_payments_with_filters.assert_called_once()
        call_args = mock_repository.get_payments_with_filters.call_args
        assert call_args[1]["limit"] == 100

    def test_get_payments_with_filters_with_date_range(self, service, mock_repository, sample_payment_list):
        """
        Test retrieval with date range filters.
        """
        skip = 0
        limit = 20
        start_date = datetime.now() - timedelta(days=7)
        end_date = datetime.now()
        
        mock_repository.get_payments_with_filters.return_value = (sample_payment_list, 3)
        
        result = service.get_payments_with_filters(
            skip=skip,
            limit=limit,
            start_date=start_date,
            end_date=end_date
        )
        
        assert result["success"] is True
        mock_repository.get_payments_with_filters.assert_called_once()
        call_args = mock_repository.get_payments_with_filters.call_args
        assert call_args[1]["start_date"] == start_date
        assert call_args[1]["end_date"] == end_date

    def test_get_payments_with_filters_pagination(self, service, mock_repository, sample_payment_list):
        """
        Test pagination calculations.
        """
        skip = 20
        limit = 10
        total_count = 45
        
        mock_repository.get_payments_with_filters.return_value = (sample_payment_list, total_count)
        
        result = service.get_payments_with_filters(skip=skip, limit=limit)
        
        assert result["data"]["page"] == 3
        assert result["data"]["total_pages"] == 5
        assert result["data"]["per_page"] == limit

    def test_get_payments_with_filters_exception(self, service, mock_repository):
        """
        Test error handling when repository raises exception.
        """
        skip = 0
        limit = 20
        
        mock_repository.get_payments_with_filters.side_effect = Exception("Database error")
        
        result = service.get_payments_with_filters(skip=skip, limit=limit)
        
        assert result["success"] is False
        assert result["error_type"] == ERROR_PAYMENT_FAILED

    def test_get_payments_with_all_filters(self, service, mock_repository, sample_payment_list):
        """
        Test retrieval with all filter parameters applied.
        """
        skip = 0
        limit = 20
        status = "succeeded"
        payment_method = "card"
        start_date = datetime.now() - timedelta(days=7)
        end_date = datetime.now()
        user_id = 1
        
        mock_repository.get_payments_with_filters.return_value = (sample_payment_list, 1)
        
        result = service.get_payments_with_filters(
            skip=skip,
            limit=limit,
            status=status,
            payment_method=payment_method,
            start_date=start_date,
            end_date=end_date,
            user_id=user_id
        )
        
        assert result["success"] is True
        mock_repository.get_payments_with_filters.assert_called_once_with(
            skip=skip,
            limit=limit,
            status=status,
            payment_method=payment_method,
            start_date=start_date,
            end_date=end_date,
            user_id=user_id
        )

    def test_get_payments_empty_result(self, service, mock_repository):
        """
        Test retrieval when no payments match filters.
        """
        skip = 0
        limit = 20
        
        mock_repository.get_payments_with_filters.return_value = ([], 0)
        
        result = service.get_payments_with_filters(skip=skip, limit=limit)
        
        assert result["success"] is True
        assert result["data"]["items"] == []
        assert result["data"]["total"] == 0
        assert result["data"]["total_pages"] == 0

