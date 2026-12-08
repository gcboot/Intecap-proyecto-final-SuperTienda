from django.test import TestCase
from django.urls import reverse

from apps.comments.forms import CommentForm
from apps.comments.models import Comment


class CommentModelTests(TestCase):
    def test_anonymous_display_name_when_author_blank(self):
        comment = Comment.objects.create(rating=5, content="Excelente atención al cliente.")
        self.assertEqual(comment.display_name, "Anónimo")
        self.assertEqual(comment.initial, "A")

    def test_named_display_name(self):
        comment = Comment.objects.create(
            author_name="  Ana Gómez  ",
            rating=4,
            content="Muy buen servicio y productos variados.",
        )
        self.assertEqual(comment.display_name, "Ana Gómez")
        self.assertEqual(comment.initial, "A")


class CommentFormTests(TestCase):
    def test_valid_form_without_name(self):
        form = CommentForm(data={"author_name": "", "rating": 5, "content": "Muy buena experiencia."})
        self.assertTrue(form.is_valid())

    def test_invalid_form_short_content(self):
        form = CommentForm(data={"author_name": "Luis", "rating": 3, "content": "ok"})
        self.assertFalse(form.is_valid())
        self.assertIn("content", form.errors)

    def test_invalid_rating_out_of_range(self):
        form = CommentForm(data={"author_name": "Luis", "rating": 6, "content": "Buen servicio."})
        self.assertFalse(form.is_valid())
        self.assertIn("rating", form.errors)


class CommentViewsTests(TestCase):
    def test_comment_list_view(self):
        Comment.objects.create(author_name="Carlos", rating=4, content="Todo muy ordenado.")
        response = self.client.get(reverse("comment_list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Carlos")
        self.assertContains(response, "Todo muy ordenado.")

    def test_comment_create_view_post(self):
        response = self.client.post(
            reverse("comment_create"),
            data={"author_name": "", "rating": 5, "content": "Excelente servicio en tienda."},
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Comment.objects.count(), 1)
        self.assertContains(response, "Anónimo")
        self.assertContains(response, "Excelente servicio en tienda.")
