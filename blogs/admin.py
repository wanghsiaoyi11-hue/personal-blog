from django.contrib import admin

from .models import BlogPost, Project


@admin.register(BlogPost)
class BlogPostAdmin(admin.ModelAdmin):
    list_display = ('title', 'owner', 'date_added')
    list_filter = ('owner', 'date_added')
    search_fields = ('title', 'text')
    date_hierarchy = 'date_added'
    readonly_fields = ('date_added',)


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ('title', 'status', 'accent', 'is_featured', 'sort_order', 'date_added')
    list_editable = ('is_featured', 'sort_order')
    list_filter = ('status', 'is_featured', 'accent')
    search_fields = ('title', 'subtitle', 'tech')
