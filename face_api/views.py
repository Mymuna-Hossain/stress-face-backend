
import os
import tempfile
import logging

import cv2
import numpy as np

from rest_framework.decorators import api_view, parser_classes
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.response import Response
from rest_framework import status

logger = logging.getLogger(__name__)


@api_view(["POST"])
@parser_classes([MultiPartParser, FormParser])
def face_stress_analysis(request):

    uploaded_image = request.FILES.get("image")

    if uploaded_image is None:
        return Response(
            {"error": "Upload an image using the 'image' field."},
            status=status.HTTP_400_BAD_REQUEST
        )

    if uploaded_image.size > 5 * 1024 * 1024:
        return Response(
            {"error": "Image is too large. Maximum size is 5 MB."},
            status=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE
        )

    temp_path = None

    try:
        suffix = os.path.splitext(uploaded_image.name)[1] or ".jpg"

        with tempfile.NamedTemporaryFile(
            suffix=suffix,
            delete=False
        ) as temp_file:
            for chunk in uploaded_image.chunks():
                temp_file.write(chunk)

            temp_path = temp_file.name

        image = cv2.imread(temp_path)

        if image is None:
            return Response(
                {"error": "Invalid image file."},
                status=status.HTTP_400_BAD_REQUEST
            )

        height, width = image.shape[:2]
        max_dimension = 480

        if max(height, width) > max_dimension:
            scale = max_dimension / max(height, width)

            image = cv2.resize(
                image,
                (
                    int(width * scale),
                    int(height * scale)
                ),
                interpolation=cv2.INTER_AREA
            )

            cv2.imwrite(temp_path, image)

        del image

        # Load DeepFace only when a request arrives
        from deepface import DeepFace

        result = DeepFace.analyze(
            img_path=temp_path,
            actions=["emotion"],
            enforce_detection=True
        )

        if isinstance(result, list):
            if not result:
                return Response(
                    {"error": "No face detected in the image."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            result = result[0]

        emotions = result.get("emotion", {})

        face_score = (
            float(emotions.get("fear", 0)) * 1.0
            + float(emotions.get("sad", 0)) * 0.8
            + float(emotions.get("angry", 0)) * 0.7
            + float(emotions.get("disgust", 0)) * 0.5
            + float(emotions.get("surprise", 0)) * 0.2
        )

        face_score = float(np.clip(face_score, 0, 100))

        if face_score <= 20:
            level = "Low"
        elif face_score <= 50:
            level = "Moderate"
        else:
            level = "High"

        return Response({
            "dominant_emotion": result.get("dominant_emotion"),
            "emotion_scores": emotions,
            "face_stress_score": round(face_score, 2),
            "face_stress_level": level,
            "message": (
                "Experimental facial-emotion estimate; "
                "not a validated medical stress assessment."
            )
        })

    except Exception as e:
        logger.exception("FACE ANALYSIS FAILED")

        return Response(
            {
                "error": "Face analysis failed",
                "details": str(e),
                "error_type": type(e).__name__
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

    finally:
        if temp_path and os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except OSError:
                logger.exception("FACE TEMP FILE CLEANUP FAILED")
