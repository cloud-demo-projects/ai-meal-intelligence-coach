import base64
import io
import json
import os
import unittest
from unittest.mock import patch

import azure.functions as func
from PIL import Image


def picture(fmt="JPEG"):
    out = io.BytesIO()
    exif = Image.Exif()
    exif[270] = "private caption"
    exif[274] = 6
    Image.new("RGB", (50, 30), "green").save(out, fmt, exif=exif)
    return out.getvalue()


class PhotoTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict(os.environ, AZURE_OPENAI_DEPLOYMENT="test",
            AZURE_OPENAI_API_KEY="test", AZURE_OPENAI_API_VERSION="test",
            AZURE_OPENAI_ENDPOINT="https://example.com"))
        from routes import photo
        self.route = photo.upload_meal_photo
        client = self.enterContext(patch("ai.azureopenai_client.client"))
        self.create = client.with_options.return_value.chat.completions.create
        self.choice = self.create.return_value.choices[0]
        self.choice.finish_reason = "stop"
        self.choice.message.content = json.dumps({
            "mealText": "Brown rice with peas",
            "foods": [{"name":"brown rice", "impactScore":7}],
            "macros": {"protein":"5 g", "carbs":"40 g", "fat":"2 g"},
            "impactScore":5, "predictedSpike":"unknown", "suggestions":[]
        })

    def upload(self, data, field="file"):
        body = (b'--boundary\r\nContent-Disposition: form-data; name="' + field.encode()
                + b'"; filename="meal.jpg"\r\nContent-Type: image/jpeg\r\n\r\n'
                + data + b'\r\n--boundary--\r\n')
        return self.route(func.HttpRequest(method="POST", url="/api/analyze_photo",
            headers={"Content-Type":"multipart/form-data; boundary=boundary"}, body=body))

    def test_reads_real_multipart_normalizes_and_strips_metadata(self):
        for fmt in ("JPEG", "PNG", "WEBP"):
            with self.subTest(fmt=fmt):
                response = self.upload(picture(fmt))
                self.assertEqual(response.status_code, 200)
                result = json.loads(response.get_body())
                self.assertEqual(result["analysis"]["foods"][0]["name"], "brown rice")
                self.assertEqual(result["analysis"]["impactScore"], 5)
                self.assertEqual(result["analysis"]["foods"][0]["impactScore"], 7)
                url = self.create.call_args.kwargs["messages"][1]["content"][1]["image_url"]["url"]
                self.assertTrue(url.startswith("data:image/jpeg;base64,"))
                with Image.open(io.BytesIO(base64.b64decode(url.split(",")[1]))) as image:
                    self.assertFalse(image.getexif())
                    self.assertEqual(image.size, (30,50))
        self.assertEqual(self.create.call_count, 3)

    def test_invalid_images_stop_before_ai(self):
        self.assertEqual(self.upload(b"fake").status_code, 415)
        self.assertEqual(self.upload(b"").status_code, 400)
        self.assertEqual(self.upload(b"fake", "wrong").status_code, 400)
        with patch("routes.photo.MAX_BYTES", 10):
            self.assertEqual(self.upload(picture()).status_code, 413)
        with patch("routes.photo.MAX_PIXELS", 100):
            self.assertEqual(self.upload(picture()).status_code, 413)
        self.create.assert_not_called()

    def test_no_food_and_invalid_analysis(self):
        self.choice.message.content = '{"mealText":null}'
        self.assertEqual(self.upload(picture()).status_code, 422)
        self.choice.message.content = 'not json'
        with self.assertLogs(level="WARNING"):
            self.assertEqual(self.upload(picture()).status_code, 502)

    def test_provider_failure(self):
        from openai import OpenAIError
        self.create.side_effect = OpenAIError("private error")
        with self.assertLogs(level="WARNING"):
            response = self.upload(picture())
        self.assertEqual(response.status_code, 503)
        self.assertNotIn(b"private",response.get_body())

    def test_description_fallback_and_nested_analysis(self):
        data = json.loads(self.choice.message.content)
        name = data.pop("mealText")
        self.choice.message.content = json.dumps(data)
        self.assertEqual(json.loads(self.upload(picture()).get_body())["mealText"], "brown rice")
        self.choice.message.content = json.dumps({"mealText": name, "analysis": data})
        self.assertEqual(self.upload(picture()).status_code, 200)
