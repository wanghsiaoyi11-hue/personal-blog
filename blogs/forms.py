from django import forms

from .models import BlogPost


class BlogPostForm(forms.ModelForm):
    """新建与编辑共用：只有标题和正文，作者由视图写入。"""

    class Meta:
        model = BlogPost
        fields = ['title', 'text']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'input',
                'placeholder': '给这篇文章起一个标题',
                'maxlength': 200,
            }),
            'text': forms.Textarea(attrs={
                'class': 'textarea',
                'rows': 10,
                'placeholder': '正文。空行分段，换行会被保留。',
            }),
        }

    def clean_title(self):
        title = self.cleaned_data['title'].strip()
        if not title:
            raise forms.ValidationError('标题不能为空。')
        return title

    def clean_text(self):
        text = self.cleaned_data['text'].strip()
        if not text:
            raise forms.ValidationError('正文不能为空。')
        return text
