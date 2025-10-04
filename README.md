# Attendance Management System

A comprehensive attendance management system with facial recognition capabilities, built using Python Flask, OpenCV, and face_recognition library.

## Features

- **Student Management**: Add, edit, and manage student records
- **Facial Recognition**: Automatic attendance marking using face recognition
- **Manual Attendance**: Traditional manual attendance marking
- **Reports & Analytics**: Generate PDF reports and view attendance statistics
- **User-Friendly Interface**: Modern, responsive web interface
- **Real-time Recognition**: Live camera feed for instant face recognition

## Technology Stack

- **Backend**: Python Flask
- **Database**: SQLite
- **Face Recognition**: OpenCV + face_recognition library
- **Frontend**: HTML5, CSS3, Bootstrap 5, JavaScript
- **Reports**: ReportLab for PDF generation

## Installation

### Prerequisites

- Python 3.7 or higher
- Webcam or camera device
- pip package manager

### Setup Instructions

1. **Clone or download the project files**

2. **Install required packages**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the application**:
   ```bash
   python app.py
   ```

4. **Access the application**:
   - Open your web browser
   - Navigate to `http://localhost:5000`
   - For demo purposes, use any email and password to login

## Usage Guide

### 1. Login
- Use any email and password for demo purposes
- The system will create a teacher account automatically

### 2. Student Management
- Navigate to "Students" section
- Click "Add New Student" to register students
- Upload a clear face photo for facial recognition
- Student face encodings are automatically generated

### 3. Attendance Management
- **Manual Attendance**: Go to "Attendance" section to mark attendance manually
- **Facial Recognition**: Use "Face Recognition" section for automatic attendance
- Start camera and position student in front of it
- System automatically recognizes and marks attendance

### 4. Reports & Analytics
- View attendance summaries and statistics
- Download PDF reports
- Export data to CSV/Excel format
- Monitor attendance trends and patterns

## System Requirements

### Minimum Requirements
- RAM: 4GB
- Storage: 1GB free space
- Camera: USB webcam or built-in camera
- OS: Windows 10/11, macOS 10.14+, or Ubuntu 18.04+

### Recommended Requirements
- RAM: 8GB or higher
- Camera: HD webcam (720p or higher)
- Good lighting conditions for face recognition

## Troubleshooting

### Common Issues

1. **Camera not working**:
   - Ensure camera permissions are granted
   - Check if camera is being used by another application
   - Try refreshing the page

2. **Face recognition not accurate**:
   - Ensure good lighting conditions
   - Use clear, front-facing photos for student registration
   - Avoid shadows and glare

3. **Installation errors**:
   - Make sure Python 3.7+ is installed
   - Update pip: `pip install --upgrade pip`
   - Install system dependencies for OpenCV if needed

### Performance Tips

- Use good lighting for better face recognition accuracy
- Ensure students look directly at the camera
- Keep the camera at eye level
- Register multiple photos of each student for better accuracy

## File Structure

```
attendance-management-system/
├── app.py                 # Main Flask application
├── requirements.txt       # Python dependencies
├── README.md             # This file
├── templates/            # HTML templates
│   ├── base.html
│   ├── index.html
│   ├── login.html
│   ├── dashboard.html
│   ├── students.html
│   ├── attendance.html
│   ├── facial_recognition.html
│   └── reports.html
└── attendance.db         # SQLite database (created automatically)
```

## API Endpoints

- `GET /` - Home page
- `GET /login` - Login page
- `POST /login` - Authenticate teacher
- `GET /dashboard` - Teacher dashboard
- `GET /students` - Student management
- `POST /add_student` - Add new student
- `GET /attendance` - Attendance management
- `POST /mark_attendance` - Mark attendance
- `GET /facial_recognition` - Face recognition interface
- `POST /recognize_face` - Process face recognition
- `GET /reports` - Attendance reports
- `GET /generate_pdf_report` - Download PDF report

## Security Notes

- This is a demo system for educational purposes
- In production, implement proper authentication and security measures
- Store face encodings securely
- Use HTTPS for web communication
- Implement proper user access controls

## Contributing

Feel free to contribute to this project by:
- Reporting bugs
- Suggesting new features
- Improving the user interface
- Enhancing facial recognition accuracy
- Adding new report formats

## License

This project is open source and available under the MIT License.

## Support

For technical support or questions:
- Check the troubleshooting section above
- Review the code comments for implementation details
- Ensure all dependencies are properly installed

---

**Note**: This system is designed for educational and demonstration purposes. For production use, additional security measures and optimizations should be implemented.
