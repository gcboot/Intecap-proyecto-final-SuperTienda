from django.contrib import messages
from django.db.models import Avg
from django.urls import reverse_lazy
from django.views.generic import CreateView, ListView

from .forms import CommentForm
from .models import Comment


class CommentListView(ListView):
    model = Comment
    template_name = "comments/comment_list.html"
    context_object_name = "comments"
    paginate_by = 9

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        stats = Comment.objects.aggregate(avg_rating=Avg("rating"))
        context["total_comments"] = Comment.objects.count()
        context["average_rating"] = (
            round(stats["avg_rating"], 1) if stats["avg_rating"] is not None else None
        )
        context["star_range"] = range(1, 6)
        return context


class CommentCreateView(CreateView):
    model = Comment
    form_class = CommentForm
    template_name = "comments/comment_form.html"
    success_url = reverse_lazy("comment_list")

    def form_valid(self, form):
        messages.success(
            self.request,
            "¡Gracias por tu comentario! Tu opinión y calificación han sido registradas.",
        )
        return super().form_valid(form)
