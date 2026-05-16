import logging
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from .models import BlogPost
from .serializers import BlogPostSerializer, CreateBlogPostSerializer

logger = logging.getLogger(__name__)


class BlogPostListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = BlogPost.objects.filter(is_approved=True).select_related('author')[:50]
        serializer = BlogPostSerializer(qs, many=True, context={'request': request})
        return Response({'success': True, 'results': serializer.data})


class CreateBlogPostView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def post(self, request):
        logger.info('Blog post attempt by user=%s data_keys=%s',
                    request.user.id, list(request.data.keys()))

        serializer = CreateBlogPostSerializer(data=request.data)

        if not serializer.is_valid():
            logger.warning('Blog post validation failed: %s', serializer.errors)
            return Response(
                {'success': False, 'message': 'Validation failed.', 'errors': serializer.errors},
                status=status.HTTP_400_BAD_REQUEST,
            )

        post = serializer.save(author=request.user)
        logger.info('Blog post created id=%s by user=%s', post.id, request.user.id)

        return Response(
            {'success': True, 'message': 'Post submitted for review.', 'id': post.id},
            status=status.HTTP_201_CREATED,
        )


class DeleteBlogPostView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, pk):
        try:
            post = BlogPost.objects.get(pk=pk, author=request.user)
            post.delete()
            return Response({'success': True, 'message': 'Post deleted.'})
        except BlogPost.DoesNotExist:
            return Response(
                {'success': False, 'message': 'Post not found.'},
                status=status.HTTP_404_NOT_FOUND,
            )