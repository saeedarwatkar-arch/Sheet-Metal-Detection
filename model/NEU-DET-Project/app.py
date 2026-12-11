import streamlit as st
from ultralytics import YOLO
from PIL import Image

st.set_page_config(
    page_title="Sheet Metal Defect Detector",
    page_icon="🔍",
    layout="wide"
)


MODEL_PATH = "runs/yolo11n_neu_det/weights/best.pt"

@st.cache_resource
def load_model():
    return YOLO(MODEL_PATH)


model = load_model()


st.title("🔍 Sheet Metal Defect Detection")
st.write(
    "Upload an image of a sheet-metal component to detect "
    "surface defects using YOLO."
)


uploaded_file = st.file_uploader(
    "Upload an image",
    type=["jpg", "jpeg", "png"]
)


if uploaded_file is not None:

    image = Image.open(uploaded_file)

    st.subheader("Uploaded Image")

    st.image(
        image,
        caption="Input Image",
        use_container_width=True
    )

    if st.button("🔍 Detect Defects"):

        with st.spinner("Analyzing image..."):

            results = model.predict(
                source=image,
                imgsz=320,
                conf=0.25,
                device="cpu",
                verbose=False
            )

        result = results[0]

        plotted_image = result.plot()

        st.subheader("Detection Result")

        st.image(
            plotted_image,
            caption="Detected Defects",
            use_container_width=True
        )


        if result.boxes is not None and len(result.boxes) > 0:

            st.error("⚠️ DEFECTIVE")

            st.subheader("Detected Defects")

            for box in result.boxes:

                class_id = int(box.cls[0])
                confidence = float(box.conf[0])

                class_name = model.names[class_id]

                st.write(
                    f"**{class_name}** — "
                    f"Confidence: **{confidence * 100:.2f}%**"
                )

        else:

            st.success("✅ NO DEFECT DETECTED")

            st.write(
                "The model did not detect any known defect "
                "above the confidence threshold."
            )