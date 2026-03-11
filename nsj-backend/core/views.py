# core/views.py
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from rest_framework.permissions import AllowAny


from .models import Company
from .serializers import CompanySerializer


@csrf_exempt
def cors_test(request):
    response = HttpResponse("CORS OK")
    response["Access-Control-Allow-Origin"] = "http://127.0.0.1:3000"
    response["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS"
    response["Access-Control-Allow-Headers"] = "Content-Type, X-CSRFToken"
    response["Access-Control-Allow-Credentials"] = "true"
    return response


@api_view(["GET"])
def health_check(request):
    """Health check endpoint"""
    return JsonResponse({"status": "ok", "service": "NSJ Backend"})


@api_view(["GET", "POST"])
@csrf_exempt
def company_list(request):
    if request.method == "GET":
        companies = Company.objects.all().values(
            "id", "name", "display_name", "is_active", "created_at"
        )
        return Response(list(companies))

    # POST
    data = request.data
    obj = Company.objects.create(
        name=data.get("name", ""),
        display_name=data.get("display_name", ""),
        is_active=data.get("is_active", True),
    )
    return Response(
        {
            "id": str(obj.id),
            "name": obj.name,
            "display_name": obj.display_name,
            "is_active": obj.is_active,
            "created_at": obj.created_at,
        },
        status=201,
    )


@api_view(["GET", "PUT", "PATCH", "DELETE", "OPTIONS"])
@permission_classes([AllowAny])  # or keep IsAuthenticated if you’re actually logged in
@csrf_exempt
def company_detail(request, pk):
    try:
        company = Company.objects.get(pk=pk)
    except Company.DoesNotExist:
        return Response({"error": "Company not found"}, status=404)

    if request.method in ("PUT", "PATCH"):
        data = request.data
        company.name = data.get("name", company.name)
        company.display_name = data.get("display_name", company.display_name)
        company.is_active = data.get("is_active", company.is_active)
        company.save()
        return Response(
            {
                "id": str(company.id),
                "name": company.name,
                "display_name": company.display_name,
                "is_active": company.is_active,
                "created_at": company.created_at,
            }
        )

    if request.method == "DELETE":
        company.delete()
        return Response(status=204)

    # GET/OPTIONS fall through:
    return Response(
        {
            "id": str(company.id),
            "name": company.name,
            "display_name": company.display_name,
            "is_active": company.is_active,
            "created_at": company.created_at,
        }
    )

    # # @api_view(["GET", "PUT", "PATCH", "DELETE"])
    # # @permission_classes([IsAuthenticated])
    # # def company_detail(request, pk):
    # #     """
    # #     GET     /api/companies/<uuid:pk>/   -> retrieve
    # #     PUT     /api/companies/<uuid:pk>/   -> update (full)
    # #     PATCH   /api/companies/<uuid:pk>/   -> update (partial)
    # #     DELETE  /api/companies/<uuid:pk>/   -> delete
    # #     """
    # #     company = get_object_or_404(Company, pk=pk)

    # #     if request.method == "GET":
    # #         return Response(CompanySerializer(company).data)

    # #     if request.method in ("PUT", "PATCH"):
    # #         partial = request.method == "PATCH"
    # #         serializer = CompanySerializer(company, data=request.data, partial=partial)
    # #         if serializer.is_valid():
    # #             serializer.save()
    # #             return Response(serializer.data)
    # #         return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    #     # DELETE
    #     company.delete()
    #     return Response(status=status.HTTP_204_NO_CONTENT)
