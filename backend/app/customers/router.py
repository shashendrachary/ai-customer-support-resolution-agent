"""Customer API endpoints."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.customers.dependencies import get_customer_service
from app.customers.models import CustomerStatus
from app.customers.schemas import (
    CustomerCreate,
    CustomerListResponse,
    CustomerRead,
    CustomerUpdate,
)
from app.customers.service import (
    CustomerNotFoundError,
    CustomerService,
    DuplicateEmailError,
    DuplicatePhoneError,
    InvalidPhoneError,
)

router = APIRouter(prefix="/customers", tags=["customers"])


@router.post(
    "",
    response_model=CustomerRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create customer",
)
async def create_customer(
    payload: CustomerCreate,
    service: Annotated[CustomerService, Depends(get_customer_service)],
) -> CustomerRead:
    """Create a new customer."""
    try:
        customer = await service.create_customer(payload)
        customer_data = service.format_customer_response(customer)
        return CustomerRead(**customer_data)
    except (DuplicateEmailError, DuplicatePhoneError) as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except InvalidPhoneError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get("", response_model=CustomerListResponse, summary="List customers")
async def list_customers(
    service: Annotated[CustomerService, Depends(get_customer_service)],
    status_filter: Annotated[CustomerStatus | None, Query(alias="status")] = None,
    company: str | None = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 50,
) -> CustomerListResponse:
    """List customers with optional filters and pagination."""
    customers, total = await service.list_customers(
        page=page,
        page_size=page_size,
        status=status_filter,
        company=company,
    )
    customer_reads = [CustomerRead(**service.format_customer_response(c)) for c in customers]
    return CustomerListResponse(
        items=customer_reads,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/search", response_model=CustomerListResponse, summary="Search customers")
async def search_customers(
    service: Annotated[CustomerService, Depends(get_customer_service)],
    first_name: str | None = None,
    last_name: str | None = None,
    email: str | None = None,
    phone: str | None = None,
    company: str | None = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 50,
) -> CustomerListResponse:
    """Search customers by first name, last name, email, phone, or company."""
    customers, total = await service.search_customers(
        first_name=first_name,
        last_name=last_name,
        email=email,
        phone=phone,
        company=company,
        page=page,
        page_size=page_size,
    )
    customer_reads = [CustomerRead(**service.format_customer_response(c)) for c in customers]
    return CustomerListResponse(
        items=customer_reads,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{customer_id}", response_model=CustomerRead, summary="Get customer")
async def get_customer(
    customer_id: UUID,
    service: Annotated[CustomerService, Depends(get_customer_service)],
) -> CustomerRead:
    """Get a customer by ID."""
    try:
        customer = await service.get_customer(customer_id)
        customer_data = service.format_customer_response(customer)
        return CustomerRead(**customer_data)
    except CustomerNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.patch("/{customer_id}", response_model=CustomerRead, summary="Update customer")
async def update_customer(
    customer_id: UUID,
    payload: CustomerUpdate,
    service: Annotated[CustomerService, Depends(get_customer_service)],
) -> CustomerRead:
    """Update a customer."""
    try:
        customer = await service.update_customer(customer_id, payload)
        customer_data = service.format_customer_response(customer)
        return CustomerRead(**customer_data)
    except CustomerNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except (DuplicateEmailError, DuplicatePhoneError) as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except InvalidPhoneError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.delete("/{customer_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete customer")
async def delete_customer(
    customer_id: UUID,
    service: Annotated[CustomerService, Depends(get_customer_service)],
) -> None:
    """Delete a customer."""
    try:
        await service.delete_customer(customer_id)
    except CustomerNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
