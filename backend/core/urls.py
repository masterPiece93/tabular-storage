"""
URL configuration for core app.
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from core.views import (
    GCPProjectViewSet, AccountViewSet, DataSourceViewSet,
    FileUploadViewSet, ProcessUploadViewSet, get_bigquery_datatypes
)

router = DefaultRouter()
router.register(r'projects', GCPProjectViewSet, basename='project')
router.register(r'accounts', AccountViewSet, basename='account')
router.register(r'datasources', DataSourceViewSet, basename='datasource')
router.register(r'file-uploads', FileUploadViewSet, basename='file-upload')
router.register(r'process', ProcessUploadViewSet, basename='process')

urlpatterns = [
    path('', include(router.urls)),
    path('bigquery/datatypes/', get_bigquery_datatypes, name='bigquery-datatypes'),
]
