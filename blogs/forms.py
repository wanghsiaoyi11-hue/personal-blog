from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm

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


class SignUpForm(UserCreationForm):
    """注册：用户名 + 两次密码；校验与提示直接用 Django 自带的（已随 zh-hans 本地化）。"""

    class Meta(UserCreationForm.Meta):
        model = get_user_model()
        fields = ('username',)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs.update({'placeholder': '用户名', 'autofocus': True})
        self.fields['password1'].widget.attrs.update({'placeholder': '密码'})
        self.fields['password2'].widget.attrs.update({'placeholder': '再输一次密码'})
