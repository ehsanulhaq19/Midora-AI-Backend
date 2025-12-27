import stripe
from typing import Dict, Any, Optional
from datetime import datetime
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)


class StripePaymentService:
    """
    Service class for Stripe payment gateway operations.
    
    This service handles all Stripe-related payment operations including
    customer creation, subscription management, and payment processing.
    """
    
    def __init__(self):
        """
        Initialize StripePaymentService with Stripe API key.
        """
        stripe.api_key = settings.stripe_secret_key
    
    def create_customer(
        self,
        email: str,
        name: Optional[str] = None,
        metadata: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """
        Create a Stripe customer.
        
        Args:
            email: Customer email address
            name: Customer name (optional)
            metadata: Additional metadata (optional)
            
        Returns:
            Dict containing Stripe customer object
        """
        try:
            customer_params = {
                "email": email,
                "metadata": metadata or {}
            }
            
            if name:
                customer_params["name"] = name
            
            customer = stripe.Customer.create(**customer_params)
            
            logger.info(f"Stripe customer created: {customer.id}")
            return {
                "success": True,
                "customer_id": customer.id,
                "customer": customer
            }
        except stripe.error.StripeError as e:
            logger.error(f"Stripe error creating customer: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "error_type": type(e).__name__
            }
        except Exception as e:
            logger.error(f"Error creating Stripe customer: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def create_subscription(
        self,
        customer_id: str,
        price_id: str,
        payment_method_id: str,
        metadata: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """
        Create a Stripe subscription.
        
        Args:
            customer_id: Stripe customer ID
            price_id: Stripe price ID
            payment_method_id: Payment method ID
            metadata: Additional metadata (optional)
            
        Returns:
            Dict containing Stripe subscription object
        """
        try:
            subscription_params = {
                "customer": customer_id,
                "items": [{"price": price_id}],
                "default_payment_method": payment_method_id,
                "expand": ["latest_invoice.payment_intent"],
                "metadata": metadata or {}
            }
            
            subscription = stripe.Subscription.create(**subscription_params)
            
            logger.info(f"Stripe subscription created: {subscription.id}")
            return {
                "success": True,
                "subscription_id": subscription.id,
                "subscription": subscription,
                "status": subscription.status,
                "current_period_start": datetime.fromtimestamp(subscription.current_period_start),
                "current_period_end": datetime.fromtimestamp(subscription.current_period_end)
            }
        except stripe.error.StripeError as e:
            logger.error(f"Stripe error creating subscription: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "error_type": type(e).__name__
            }
        except Exception as e:
            logger.error(f"Error creating Stripe subscription: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def cancel_subscription(
        self,
        subscription_id: str,
        cancel_at_period_end: bool = True
    ) -> Dict[str, Any]:
        """
        Cancel a Stripe subscription.
        
        Args:
            subscription_id: Stripe subscription ID
            cancel_at_period_end: Whether to cancel at period end (default: True)
            
        Returns:
            Dict containing cancellation result
        """
        try:
            if cancel_at_period_end:
                subscription = stripe.Subscription.modify(
                    subscription_id,
                    cancel_at_period_end=True
                )
            else:
                subscription = stripe.Subscription.delete(subscription_id)
            
            logger.info(f"Stripe subscription canceled: {subscription_id}")
            return {
                "success": True,
                "subscription_id": subscription.id if hasattr(subscription, 'id') else subscription_id,
                "canceled": True,
                "cancel_at_period_end": cancel_at_period_end,
                "subscription": subscription if cancel_at_period_end else None
            }
        except stripe.error.StripeError as e:
            logger.error(f"Stripe error canceling subscription: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "error_type": type(e).__name__
            }
        except Exception as e:
            logger.error(f"Error canceling Stripe subscription: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def get_subscription(self, subscription_id: str) -> Dict[str, Any]:
        """
        Retrieve a Stripe subscription.
        
        Args:
            subscription_id: Stripe subscription ID
            
        Returns:
            Dict containing subscription details
        """
        try:
            subscription = stripe.Subscription.retrieve(subscription_id)
            
            return {
                "success": True,
                "subscription": subscription,
                "status": subscription.status,
                "current_period_start": datetime.fromtimestamp(subscription.current_period_start),
                "current_period_end": datetime.fromtimestamp(subscription.current_period_end)
            }
        except stripe.error.StripeError as e:
            logger.error(f"Stripe error retrieving subscription: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "error_type": type(e).__name__
            }
        except Exception as e:
            logger.error(f"Error retrieving Stripe subscription: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def update_subscription(
        self,
        subscription_id: str,
        price_id: Optional[str] = None,
        metadata: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """
        Update a Stripe subscription.
        
        Args:
            subscription_id: Stripe subscription ID
            price_id: New price ID (for upgrade/downgrade)
            metadata: Additional metadata (optional)
            
        Returns:
            Dict containing updated subscription
        """
        try:
            update_params = {}
            
            if price_id:
                subscription = stripe.Subscription.retrieve(subscription_id)
                update_params["items"] = [{
                    "id": subscription["items"]["data"][0].id,
                    "price": price_id
                }]
                update_params["proration_behavior"] = "create_prorations"
            
            if metadata:
                update_params["metadata"] = metadata
            
            subscription = stripe.Subscription.modify(subscription_id, **update_params)
            
            logger.info(f"Stripe subscription updated: {subscription_id}")
            return {
                "success": True,
                "subscription": subscription,
                "status": subscription.status
            }
        except stripe.error.StripeError as e:
            logger.error(f"Stripe error updating subscription: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "error_type": type(e).__name__
            }
        except Exception as e:
            logger.error(f"Error updating Stripe subscription: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def pause_subscription(self, subscription_id: str) -> Dict[str, Any]:
        """
        Pause a Stripe subscription.
        
        Args:
            subscription_id: Stripe subscription ID
            
        Returns:
            Dict containing pause result
        """
        try:
            subscription = stripe.Subscription.modify(
                subscription_id,
                pause_collection={"behavior": "mark_uncollectible"}
            )
            
            logger.info(f"Stripe subscription paused: {subscription_id}")
            return {
                "success": True,
                "subscription": subscription,
                "paused": True
            }
        except stripe.error.StripeError as e:
            logger.error(f"Stripe error pausing subscription: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "error_type": type(e).__name__
            }
        except Exception as e:
            logger.error(f"Error pausing Stripe subscription: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def resume_subscription(self, subscription_id: str) -> Dict[str, Any]:
        """
        Resume a paused Stripe subscription.
        
        Args:
            subscription_id: Stripe subscription ID
            
        Returns:
            Dict containing resume result
        """
        try:
            subscription = stripe.Subscription.modify(
                subscription_id,
                pause_collection=None
            )
            
            logger.info(f"Stripe subscription resumed: {subscription_id}")
            return {
                "success": True,
                "subscription": subscription,
                "resumed": True
            }
        except stripe.error.StripeError as e:
            logger.error(f"Stripe error resuming subscription: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "error_type": type(e).__name__
            }
        except Exception as e:
            logger.error(f"Error resuming Stripe subscription: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def attach_payment_method_to_customer(
        self,
        payment_method_id: str,
        customer_id: str
    ) -> Dict[str, Any]:
        """
        Attach a payment method to a customer.
        
        Args:
            payment_method_id: Payment method ID
            customer_id: Customer ID
            
        Returns:
            Dict containing attachment result
        """
        try:
            payment_method = stripe.PaymentMethod.attach(
                payment_method_id,
                customer=customer_id
            )
            
            stripe.Customer.modify(
                customer_id,
                invoice_settings={"default_payment_method": payment_method_id}
            )
            
            logger.info(f"Payment method attached to customer: {customer_id}")
            return {
                "success": True,
                "payment_method": payment_method
            }
        except stripe.error.StripeError as e:
            logger.error(f"Stripe error attaching payment method: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "error_type": type(e).__name__
            }
        except Exception as e:
            logger.error(f"Error attaching payment method: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def get_payment_method(self, payment_method_id: str) -> Dict[str, Any]:
        """
        Retrieve a payment method from Stripe.
        
        Args:
            payment_method_id: Stripe payment method ID
            
        Returns:
            Dict containing payment method details
        """
        try:
            payment_method = stripe.PaymentMethod.retrieve(payment_method_id)
            
            card_info = None
            card_name = None
            last_4_digits = None
            saved_card_info = {}
            
            if hasattr(payment_method, 'card') and payment_method.card:
                card_info = payment_method.card
                last_4_digits = card_info.get('last4', '')
                card_name = f"{card_info.get('brand', '').upper()} •••• {last_4_digits}" if last_4_digits else None
                saved_card_info = {
                    "brand": card_info.get('brand'),
                    "exp_month": card_info.get('exp_month'),
                    "exp_year": card_info.get('exp_year'),
                    "last4": card_info.get('last4'),
                    "country": card_info.get('country')
                }
            
            logger.info(f"Stripe payment method retrieved: {payment_method_id}")
            return {
                "success": True,
                "payment_method": payment_method,
                "card_info": card_info,
                "card_name": card_name,
                "last_4_digits": last_4_digits,
                "saved_card_info": saved_card_info
            }
        except stripe.error.StripeError as e:
            logger.error(f"Stripe error retrieving payment method: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "error_type": type(e).__name__
            }
        except Exception as e:
            logger.error(f"Error retrieving Stripe payment method: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def create_price(
        self,
        amount: float,
        currency: str = "usd",
        interval: str = "month",
        product_name: Optional[str] = None,
        metadata: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """
        Create a Stripe price for a product.
        
        Args:
            amount: Price amount in cents
            currency: Currency code (default: usd)
            interval: Billing interval (month or year)
            product_name: Product name (optional)
            metadata: Additional metadata (optional)
            
        Returns:
            Dict containing price object
        """
        try:
            if product_name:
                product = stripe.Product.create(name=product_name)
                product_id = product.id
            else:
                product_id = None
            
            price_params = {
                "unit_amount": int(amount * 100),
                "currency": currency,
                "recurring": {"interval": interval}
            }
            
            if product_id:
                price_params["product"] = product_id
            
            if metadata:
                price_params["metadata"] = metadata
            
            price = stripe.Price.create(**price_params)
            
            logger.info(f"Stripe price created: {price.id}")
            return {
                "success": True,
                "price_id": price.id,
                "price": price
            }
        except stripe.error.StripeError as e:
            logger.error(f"Stripe error creating price: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "error_type": type(e).__name__
            }
        except Exception as e:
            logger.error(f"Error creating Stripe price: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }



