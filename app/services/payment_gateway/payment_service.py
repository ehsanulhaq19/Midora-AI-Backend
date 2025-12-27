from typing import Dict, Any, Optional
from app.services.payment_gateway.stripe_payment_service import StripePaymentService
from app.services.payment_gateway.paypal_payment_service import PayPalPaymentService
from app.models.payment import PaymentProvider
import logging

logger = logging.getLogger(__name__)


class PaymentService:
    """
    General payment service that works with all payment gateways.
    
    This service acts as a facade for different payment gateway services
    and provides a unified interface for payment operations.
    """
    
    def __init__(self):
        """
        Initialize PaymentService with payment gateway services.
        """
        self.stripe_service = StripePaymentService()
        self.paypal_service = PayPalPaymentService()
    
    def _get_service(self, provider: PaymentProvider):
        """
        Get the appropriate payment gateway service based on provider.
        
        Args:
            provider: Payment provider enum
            
        Returns:
            Payment gateway service instance
        """
        if provider == PaymentProvider.STRIPE:
            return self.stripe_service
        elif provider == PaymentProvider.PAYPAL:
            return self.paypal_service
        else:
            raise ValueError(f"Unsupported payment provider: {provider}")
    
    def create_customer(
        self,
        provider: PaymentProvider,
        email: str,
        name: Optional[str] = None,
        metadata: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """
        Create a customer in the specified payment gateway.
        
        Args:
            provider: Payment provider
            email: Customer email address
            name: Customer name (optional)
            metadata: Additional metadata (optional)
            
        Returns:
            Dict containing customer creation result
        """
        service = self._get_service(provider)
        return service.create_customer(email=email, name=name, metadata=metadata)
    
    def create_subscription(
        self,
        provider: PaymentProvider,
        customer_id: str,
        price_id: str,
        payment_method_id: str,
        metadata: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """
        Create a subscription in the specified payment gateway.
        
        Args:
            provider: Payment provider
            customer_id: Customer ID
            price_id: Price/Plan ID
            payment_method_id: Payment method ID
            metadata: Additional metadata (optional)
            
        Returns:
            Dict containing subscription creation result
        """
        service = self._get_service(provider)
        if provider == PaymentProvider.STRIPE:
            return service.create_subscription(
                customer_id=customer_id,
                price_id=price_id,
                payment_method_id=payment_method_id,
                metadata=metadata
            )
        elif provider == PaymentProvider.PAYPAL:
            return service.create_subscription(
                customer_id=customer_id,
                plan_id=price_id,
                payment_method_id=payment_method_id,
                metadata=metadata
            )
    
    def cancel_subscription(
        self,
        provider: PaymentProvider,
        subscription_id: str,
        cancel_at_period_end: bool = True
    ) -> Dict[str, Any]:
        """
        Cancel a subscription in the specified payment gateway.
        
        Args:
            provider: Payment provider
            subscription_id: Subscription ID
            cancel_at_period_end: Whether to cancel at period end
            
        Returns:
            Dict containing cancellation result
        """
        service = self._get_service(provider)
        return service.cancel_subscription(
            subscription_id=subscription_id,
            cancel_at_period_end=cancel_at_period_end
        )
    
    def get_subscription(
        self,
        provider: PaymentProvider,
        subscription_id: str
    ) -> Dict[str, Any]:
        """
        Retrieve a subscription from the specified payment gateway.
        
        Args:
            provider: Payment provider
            subscription_id: Subscription ID
            
        Returns:
            Dict containing subscription details
        """
        service = self._get_service(provider)
        return service.get_subscription(subscription_id=subscription_id)
    
    def update_subscription(
        self,
        provider: PaymentProvider,
        subscription_id: str,
        price_id: Optional[str] = None,
        metadata: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """
        Update a subscription in the specified payment gateway.
        
        Args:
            provider: Payment provider
            subscription_id: Subscription ID
            price_id: New price/plan ID (for upgrade/downgrade)
            metadata: Additional metadata (optional)
            
        Returns:
            Dict containing updated subscription
        """
        service = self._get_service(provider)
        if provider == PaymentProvider.STRIPE:
            return service.update_subscription(
                subscription_id=subscription_id,
                price_id=price_id,
                metadata=metadata
            )
        elif provider == PaymentProvider.PAYPAL:
            return service.update_subscription(
                subscription_id=subscription_id,
                plan_id=price_id,
                metadata=metadata
            )
    
    def pause_subscription(
        self,
        provider: PaymentProvider,
        subscription_id: str
    ) -> Dict[str, Any]:
        """
        Pause a subscription in the specified payment gateway.
        
        Args:
            provider: Payment provider
            subscription_id: Subscription ID
            
        Returns:
            Dict containing pause result
        """
        service = self._get_service(provider)
        return service.pause_subscription(subscription_id=subscription_id)
    
    def resume_subscription(
        self,
        provider: PaymentProvider,
        subscription_id: str
    ) -> Dict[str, Any]:
        """
        Resume a paused subscription in the specified payment gateway.
        
        Args:
            provider: Payment provider
            subscription_id: Subscription ID
            
        Returns:
            Dict containing resume result
        """
        service = self._get_service(provider)
        return service.resume_subscription(subscription_id=subscription_id)
    
    def attach_payment_method_to_customer(
        self,
        provider: PaymentProvider,
        payment_method_id: str,
        customer_id: str
    ) -> Dict[str, Any]:
        """
        Attach a payment method to a customer.
        
        Args:
            provider: Payment provider
            payment_method_id: Payment method ID
            customer_id: Customer ID
            
        Returns:
            Dict containing attachment result
        """
        if provider != PaymentProvider.STRIPE:
            return {
                "success": False,
                "error": f"Payment method attachment not supported for {provider.value}"
            }
        
        service = self._get_service(provider)
        return service.attach_payment_method_to_customer(
            payment_method_id=payment_method_id,
            customer_id=customer_id
        )
    
    def get_payment_method(
        self,
        provider: PaymentProvider,
        payment_method_id: str
    ) -> Dict[str, Any]:
        """
        Retrieve a payment method from the specified payment gateway.
        
        Args:
            provider: Payment provider
            payment_method_id: Payment method ID
            
        Returns:
            Dict containing payment method details
        """
        if provider != PaymentProvider.STRIPE:
            return {
                "success": False,
                "error": f"Payment method retrieval not supported for {provider.value}"
            }
        
        service = self._get_service(provider)
        return service.get_payment_method(payment_method_id=payment_method_id)



