# 🖱️ GestureMouse – Advanced AI Virtual Mouse

Control your computer using simple hand gestures! GestureMouse is an AI-powered virtual mouse built with Python, OpenCV, and MediaPipe. It uses real-time hand tracking and gesture recognition to perform mouse operations without requiring a physical mouse.

## ✨ Features

- 🖐️ **Hand Tracking:** Detects and tracks hand landmarks in real time using MediaPipe.
- 🎯 **Cursor Movement:** Move the mouse cursor using your index finger.
- 👆 **Left Click:** Perform a left click using a thumb and index finger pinch.
- 👌 **Double Click:** Double-click using two quick, separate pinch gestures.
- 🤏 **Right Click:** Perform a right click using a thumb and middle finger pinch.
- 🖱️ **Drag and Drop:** Hold a thumb and ring finger pinch to drag objects.
- 📜 **Scrolling:** Scroll using the index and middle fingers.
- ⏸️ **Pause and Resume:** Pause gesture controls with an open palm and resume with a fist.
- ⚡ **Real-Time Processing:** Uses webcam input for live gesture recognition.

## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| Python | Core programming language |
| OpenCV | Webcam access and image processing |
| MediaPipe | Hand tracking and landmark detection |
| NumPy | Numerical operations |
| PyAutoGUI | Mouse automation and control |

## 📂 Project Structure

```text
GestureMouse/
├── main.py                 entry point, command-line options
├── hand_tracking.py        webcam + MediaPipe Hand Landmarker loop
├── gesture_recognition.py  fingers, pinches, gesture labels, debouncing
├── gesture_controller.py   gesture -> mouse action state machines
├── mouse_controller.py     PyAutoGUI wrapper (smoothing, click, drag, scroll)
├── ui.py                   camera overlay drawing
├── config.py               all adjustable settings
├── utils.py                small helpers
├── download_model.py       downloads models/hand_landmarker.task
├── tests/test_gestures.py  offline unit tests (synthetic landmarks)
├── models/                 hand_landmarker.task
├── requirements.txt
└── README.md
```

## ⚙️ Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/GestureMouse.git
```

### 2. Navigate to the project directory

```bash
cd GestureMouse
```

### 3. Create a virtual environment

```bash
python -m venv venv
```

### 4. Activate the virtual environment

**Windows PowerShell:**

```powershell
.\venv\Scripts\Activate.ps1
```

### 5. Install dependencies

```bash
pip install -r requirements.txt
```

### 6. Download the MediaPipe hand landmark model

Make sure the MediaPipe Hand Landmarker model is available at:

```text
models/hand_landmarker.task
```

If the model is not included in the repository, download the official model from the [MediaPipe Hand Landmarker documentation](https://ai.google.dev/edge/mediapipe/solutions/vision/hand_landmarker).

### 7. Run the application

```bash
python main.py
```

Allow webcam access when prompted.

## 🖐️ Gesture Controls

| Hand Gesture | Action |
|---|---|
| Move index finger | Move cursor |
| Thumb + index pinch | Left click |
| Two quick thumb + index pinches | Double click |
| Thumb + middle finger pinch | Right click |
| Thumb + ring finger pinch | Drag and drop |
| Index + middle fingers | Scroll |
| Open palm | Pause controls |
| Closed fist | Resume controls |

*Gesture thresholds and behavior may be adjusted in `config.py` and the gesture recognition module.*

## 🧠 How It Works

GestureMouse follows a simple computer vision pipeline:

1. **Webcam Input:** OpenCV captures live video from the webcam.
2. **Hand Detection:** MediaPipe detects the hand and identifies 21 hand landmarks.
3. **Gesture Recognition:** The landmark positions are analyzed to identify hand gestures.
4. **Mouse Control:** PyAutoGUI translates recognized gestures into mouse operations.
5. **Real-Time Feedback:** OpenCV displays the camera feed and tracking information.

### System Workflow

```text
Webcam
   |
   v
OpenCV Video Capture
   |
   v
MediaPipe Hand Tracking
   |
   v
21 Hand Landmarks
   |
   v
Gesture Recognition
   |
   v
Mouse Controller
   |
   v
Cursor / Click / Scroll / Drag
```

## 🔮 Future Improvements

- Support for both hands.
- Custom gesture configuration.
- Improved gesture recognition accuracy.
- Machine learning-based gesture classification.
- GUI for changing mouse settings.
- Gesture-based keyboard shortcuts.
- Performance optimization for low-end systems.

## ⚠️ Safety Notes

- Use the application in a clear desktop environment while testing.
- Keep your hand visible to the webcam.
- Press `Q` to exit the application.
- PyAutoGUI's failsafe is enabled; moving the cursor to the top-left screen corner can trigger it.
- Be careful when testing drag-and-drop because the application controls your actual mouse.

## 🎓 Project Information

**Project Name:** GestureMouse – Advanced AI Virtual Mouse  
**Domain:** Artificial Intelligence / Machine Learning / Computer Vision  
**Language:** Python

This project demonstrates how computer vision and hand gesture recognition can be used to create a touchless human-computer interaction system.

## 👨‍💻 Author

**JEEVAN AE**

If you find this project interesting, consider giving the repository a ⭐ on GitHub!

---

*Built with Python, OpenCV, MediaPipe, and a little bit of hand magic!* ✨
