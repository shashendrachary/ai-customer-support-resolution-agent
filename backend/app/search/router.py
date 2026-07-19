"""Unified search API routes."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.search.dependencies import get_search_service
from app.search.schemas import SearchResource, SearchResponse
from app.search.service import SearchService

router = APIRouter(prefix="/search", tags=["search"])


@router.get(
    "",
    response_model=SearchResponse,
    response_model_exclude_none=True,
    summary="Search support resources",
    description=(
        "Search customers, agents, tickets, conversations, and knowledge articles "
        "with one case-insensitive keyword query."
    ),
)
async def search_resources(
    service: Annotated[SearchService, Depends(get_search_service)],
    q: Annotated[str, Query(min_length=1, description="Keyword query to search for.")],
    resource: Annotated[
        SearchResource,
        Query(description="Resource target to search."),
    ] = SearchResource.ALL,
    page: Annotated[int, Query(ge=1, description="Result page number.")] = 1,
    page_size: Annotated[int, Query(ge=1, le=100, description="Results per resource.")] = 50,
) -> SearchResponse:
    """Run unified search across requested support resources."""
    return await service.search(query=q, resource=resource, page=page, page_size=page_size)
