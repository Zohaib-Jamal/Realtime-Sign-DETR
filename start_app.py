import subprocess
import sys
import os

def main():
    print("Starting Sign Language Detection App...")
    print("=====================================")
    
    # Change to the project directory
    project_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(project_dir)
    
    print("Starting Flask backend server...")
    
    # Start the Flask app
    try:
        flask_process = subprocess.Popen([
            sys.executable, "app.py"
        ])
        
        print("\nFlask server started successfully!")
        print("The app will be available at: http://localhost:5000")
        print("\nPress Ctrl+C to stop the server")
        
        # Wait for the process to complete
        flask_process.wait()
        
    except KeyboardInterrupt:
        print("\n\nShutting down servers...")
        if 'flask_process' in locals():
            flask_process.terminate()
        print("Servers stopped.")
    except Exception as e:
        print(f"Error starting application: {e}")

if __name__ == "__main__":
    main()