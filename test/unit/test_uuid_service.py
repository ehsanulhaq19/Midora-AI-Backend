"""
Unit tests for the simplified UUID service with section reversal encoding.
"""

import pytest
import uuid
from app.services.uuid_service import UUIDService
from app.constants.error_types import ERROR_INVALID_UUID, ERROR_INVALID_ENCODED_UUID, ERROR_INVALID_ENCODED_USER_ID
from app.constants.error_messages import ERROR_MESSAGES


class TestUUIDService:
    """
    Test suite for UUIDService with section reversal encoding.
    """

    @pytest.fixture
    def uuid_service(self):
        """
        Create a UUIDService instance for testing.
        """
        return UUIDService()

    @pytest.fixture
    def sample_uuids(self):
        """
        Provide sample UUIDs for testing.
        """
        return [
            "550e8400-e29b-41d4-a716-446655440000",
            "123e4567-e89b-12d3-a456-426614174000",
            "a1a2a3a4-b1b2-c1c2-d1d2-d3d4d5d6d7d8",
            "00000000-0000-0000-0000-000000000000",
            "ffffffff-ffff-ffff-ffff-ffffffffffff",
            str(uuid.uuid4()),
            str(uuid.uuid4()),
        ]

    def test_uuid_service_initialization(self, uuid_service):
        """
        Test UUIDService initialization.
        """
        assert uuid_service is not None
        assert hasattr(uuid_service, 'key')
        assert hasattr(uuid_service, 'cipher')

    def test_section_reversal_logic(self, uuid_service):
        """
        Test that section reversal works correctly.
        """
        # Test with simple example
        original = "abcde-fghij-klmno-pqrst"
        expected_encoded = "edcba-jihgf-onmlk-tsrqp"
        
        encoded = uuid_service.encode_uuid(original)
        assert encoded == expected_encoded
        
        decoded = uuid_service.decode_uuid(encoded)
        assert decoded == original

    def test_encode_uuid_structure_preservation(self, uuid_service, sample_uuids):
        """
        Test that encoded UUIDs maintain UUID structure (8-4-4-4-12 format).
        """
        for original_uuid in sample_uuids:
            encoded_uuid = uuid_service.encode_uuid(original_uuid)
            
            # Check UUID structure
            assert len(encoded_uuid) == 36
            assert encoded_uuid.count('-') == 4
            assert uuid_service.is_uuid_format(encoded_uuid)
            
            # Check UUID format validation
            try:
                uuid.UUID(encoded_uuid)
            except ValueError:
                pytest.fail(f"Encoded UUID {encoded_uuid} is not a valid UUID format")

    def test_encode_uuid_round_trip(self, uuid_service, sample_uuids):
        """
        Test encoding and decoding round-trip functionality.
        """
        for original_uuid in sample_uuids:
            encoded_uuid = uuid_service.encode_uuid(original_uuid)
            decoded_uuid = uuid_service.decode_uuid(encoded_uuid)
            
            assert decoded_uuid == original_uuid

    def test_specific_failing_uuid(self, uuid_service):
        """
        Test the specific UUID that was failing in the original implementation.
        """
        original_uuid = "91e608f5-b334-4469-8499-440df571d8fb"
        
        encoded_uuid = uuid_service.encode_uuid(original_uuid)
        decoded_uuid = uuid_service.decode_uuid(encoded_uuid)
        
        assert decoded_uuid == original_uuid
        assert uuid_service.is_uuid_format(encoded_uuid)

    def test_encode_uuid_with_uuid_object(self, uuid_service):
        """
        Test encoding UUID objects (not just strings).
        """
        uuid_obj = uuid.uuid4()
        original_uuid = str(uuid_obj)
        
        encoded_uuid = uuid_service.encode_uuid(uuid_obj)
        decoded_uuid = uuid_service.decode_uuid(encoded_uuid)
        
        assert decoded_uuid == original_uuid

    def test_encode_uuid_invalid_input(self, uuid_service):
        """
        Test encoding with invalid UUID inputs.
        """
        invalid_uuids = [
            "invalid-uuid",
            "550e8400-e29b-41d4-a716-44665544000",  # Too short
            "550e8400-e29b-41d4-a716-4466554400000",  # Too long
            "550e8400-e29b-41d4-a716-44665544000g",  # Invalid character
            "",
            None,
        ]
        
        for invalid_uuid in invalid_uuids:
            with pytest.raises(ValueError) as exc_info:
                uuid_service.encode_uuid(invalid_uuid)
            assert ERROR_MESSAGES[ERROR_INVALID_UUID] in str(exc_info.value)

    def test_decode_uuid_invalid_input(self, uuid_service):
        """
        Test decoding with invalid encoded UUID inputs.
        """
        invalid_encoded_uuids = [
            "invalid-encoded-uuid",
            "550e8400-e29b-41d4-a716-44665544000",  # Too short
            "550e8400-e29b-41d4-a716-4466554400000",  # Too long
            "550e8400-e29b-41d4-a716-44665544000g",  # Invalid character
            "",
            None,
        ]
        
        for invalid_encoded_uuid in invalid_encoded_uuids:
            with pytest.raises(ValueError) as exc_info:
                uuid_service.decode_uuid(invalid_encoded_uuid)
            assert ERROR_MESSAGES[ERROR_INVALID_ENCODED_UUID] in str(exc_info.value)

    def test_is_valid_encoded_uuid(self, uuid_service, sample_uuids):
        """
        Test validation of encoded UUIDs.
        """
        for original_uuid in sample_uuids:
            encoded_uuid = uuid_service.encode_uuid(original_uuid)
            assert uuid_service.is_valid_encoded_uuid(encoded_uuid)

        # Test invalid encoded UUIDs
        invalid_encoded_uuids = [
            "invalid-encoded-uuid",
            "550e8400-e29b-41d4-a716-44665544000g",
            "",
            None,
        ]
        
        for invalid_encoded_uuid in invalid_encoded_uuids:
            assert not uuid_service.is_valid_encoded_uuid(invalid_encoded_uuid)

    def test_is_uuid_format(self, uuid_service):
        """
        Test UUID format validation.
        """
        valid_uuids = [
            "550e8400-e29b-41d4-a716-446655440000",
            "123e4567-e89b-12d3-a456-426614174000",
            "a1a2a3a4-b1b2-c1c2-d1d2-d3d4d5d6d7d8",
            "00000000-0000-0000-0000-000000000000",
            "ffffffff-ffff-ffff-ffff-ffffffffffff",
        ]
        
        for valid_uuid in valid_uuids:
            assert uuid_service.is_uuid_format(valid_uuid)

        invalid_uuids = [
            "invalid-uuid",
            "550e8400-e29b-41d4-a716-44665544000",  # Too short
            "550e8400-e29b-41d4-a716-4466554400000",  # Too long
            "550e8400-e29b-41d4-a716-44665544000g",  # Invalid character
            "550e8400e29b41d4a716446655440000",  # No hyphens
            "",
            None,
        ]
        
        for invalid_uuid in invalid_uuids:
            assert not uuid_service.is_uuid_format(invalid_uuid)

    def test_encode_user_id(self, uuid_service):
        """
        Test user ID encoding functionality.
        """
        test_user_ids = [1, 123, 999999, 2147483647]
        
        for user_id in test_user_ids:
            encoded_id = uuid_service.encode_user_id(user_id)
            
            # Check that encoded ID maintains UUID structure
            assert uuid_service.is_uuid_format(encoded_id)
            assert uuid_service.is_valid_encoded_uuid(encoded_id)

    def test_decode_user_id(self, uuid_service):
        """
        Test user ID decoding functionality.
        """
        test_user_ids = [1, 123, 999999, 2147483647]
        
        for user_id in test_user_ids:
            encoded_id = uuid_service.encode_user_id(user_id)
            decoded_id = uuid_service.decode_user_id(encoded_id)
            
            assert decoded_id == user_id

    def test_decode_user_id_invalid_input(self, uuid_service):
        """
        Test user ID decoding with invalid inputs.
        """
        invalid_encoded_ids = [
            "invalid-encoded-id",
            "550e8400-e29b-41d4-a716-44665544000g",
            "",
            None,
        ]
        
        for invalid_encoded_id in invalid_encoded_ids:
            with pytest.raises(ValueError) as exc_info:
                uuid_service.decode_user_id(invalid_encoded_id)
            assert ERROR_MESSAGES[ERROR_INVALID_ENCODED_USER_ID] in str(exc_info.value)

    def test_uuid_encoding_deterministic(self, uuid_service):
        """
        Test that UUID encoding is deterministic (same input produces same output).
        """
        original_uuid = "550e8400-e29b-41d4-a716-446655440000"
        
        encoded1 = uuid_service.encode_uuid(original_uuid)
        encoded2 = uuid_service.encode_uuid(original_uuid)
        
        assert encoded1 == encoded2

    def test_uuid_encoding_unique(self, uuid_service, sample_uuids):
        """
        Test that different UUIDs produce different encoded UUIDs.
        """
        encoded_uuids = set()
        
        for original_uuid in sample_uuids:
            encoded_uuid = uuid_service.encode_uuid(original_uuid)
            assert encoded_uuid not in encoded_uuids
            encoded_uuids.add(encoded_uuid)

    def test_edge_cases(self, uuid_service):
        """
        Test edge cases and boundary conditions.
        """
        # Test with all zeros UUID
        zero_uuid = "00000000-0000-0000-0000-000000000000"
        encoded_zero = uuid_service.encode_uuid(zero_uuid)
        decoded_zero = uuid_service.decode_uuid(encoded_zero)
        assert decoded_zero == zero_uuid

        # Test with all f's UUID
        f_uuid = "ffffffff-ffff-ffff-ffff-ffffffffffff"
        encoded_f = uuid_service.encode_uuid(f_uuid)
        decoded_f = uuid_service.decode_uuid(encoded_f)
        assert decoded_f == f_uuid

        # Test with user ID 0
        encoded_user_id_0 = uuid_service.encode_user_id(0)
        decoded_user_id_0 = uuid_service.decode_user_id(encoded_user_id_0)
        assert decoded_user_id_0 == 0

    def test_section_reversal_examples(self, uuid_service):
        """
        Test specific section reversal examples.
        """
        test_cases = [
            ("abcde-fghij-klmno-pqrst", "edcba-jihgf-onmlk-tsrqp"),
            ("12345-67890-abcde-fghij", "54321-09876-edcba-jihgf"),
            ("aaaaa-bbbbb-ccccc-ddddd", "aaaaa-bbbbb-ccccc-ddddd"),  # Palindromes
        ]
        
        for original, expected_encoded in test_cases:
            encoded = uuid_service.encode_uuid(original)
            assert encoded == expected_encoded
            
            decoded = uuid_service.decode_uuid(encoded)
            assert decoded == original 