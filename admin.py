import streamlit as st
import pandas as pd
import plotly.express as px
import os
import folium
from streamlit_folium import folium_static
import time
from datetime import datetime, timedelta
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

# Admin credentials - in a real app, use a more secure approach
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "1234"  # Same as your ADMIN_KEY

# Page configuration
st.set_page_config(
    page_title="Bangalore Health Alert - Admin Dashboard",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Authentication function
def authenticate():
    if 'authenticated' not in st.session_state:
        st.session_state.authenticated = False
        
    if st.session_state.authenticated:
        return True
        
    st.sidebar.title("Admin Login")
    username = st.sidebar.text_input("Username")
    password = st.sidebar.text_input("Password", type="password")
    
    if st.sidebar.button("Login"):
        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            st.session_state.authenticated = True
            return True
        else:
            st.sidebar.error("Invalid credentials")
            return False
    return False

# Data loading function
@st.cache_data
def load_data():
    try:
        # Update this path to the location of your data file
        return pd.read_csv("/Users/aryantiwari/Downloads/health_alert_bangalore_v2.csv")
    except FileNotFoundError:
        st.error("Health data file not found. Please check file path.")
        # Return empty DataFrame as fallback
        return pd.DataFrame(columns=["Disease", "Reported Cases", "Severity", "Date", "Locality", "Latitude", "Longitude"])

def load_subscribers():
    try:
        if os.path.exists("subscribers.csv"):
            return pd.read_csv("subscribers.csv")
        else:
            # Create empty dataframe if file doesn't exist
            empty_df = pd.DataFrame(columns=["Email", "Location"])
            empty_df.to_csv("subscribers.csv", index=False)
            return empty_df
    except Exception as e:
        st.error(f"Error loading subscribers: {e}")
        return pd.DataFrame(columns=["Email", "Location"])
        
# Function to send broadcast alerts
def send_broadcast_alert(emails, subject, message):
    sender_email = ""  # Replace with your email
    sender_password = ""  # Replace with your actual password
    
    success_count = 0
    failed_emails = []
    
    for email in emails:
        msg = MIMEMultipart()
        msg["From"] = sender_email
        msg["To"] = email
        msg["Subject"] = subject
        msg.attach(MIMEText(message, "plain"))
        
        try:
            server = smtplib.SMTP("smtp.gmail.com", 587)
            server.starttls()
            server.login(sender_email, sender_password)
            server.sendmail(sender_email, email, msg.as_string())
            server.quit()
            success_count += 1
        except Exception as e:
            failed_emails.append(f"{email} ({str(e)})")
    
    return success_count, failed_emails

# Main admin dashboard
def admin_dashboard():
    st.title("🏥 Bangalore Health Alert System - Admin Dashboard")
    
    # Load data
    df = load_data()
    subscribers_df = load_subscribers()
    
    # Create tabs for different sections
    tab1, tab2, tab3, tab4, tab5 = st.tabs(["Overview", "Disease Analysis", "Location Analysis", "User Management", "Broadcast Alerts"])
    
    with tab1:
        st.header("Dashboard Overview")
        
        # Key metrics in columns
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Total Cases", f"{df['Reported Cases'].sum():,}")
        with col2:
            st.metric("Active Diseases", f"{df['Disease'].nunique()}")
        with col3:
            st.metric("High Severity Cases", f"{df[df['Severity'] == 'High']['Reported Cases'].sum():,}")
        with col4:
            st.metric("Subscribed Users", f"{len(subscribers_df)}")
        
        # Recent data
        st.subheader("Recent Disease Reports")
        recent_data = df.sort_values("Date", ascending=False).head(10)
        st.dataframe(recent_data, use_container_width=True)
        
        # The hotspot map has been completely removed from here
    
    with tab2:
        st.header("Disease Analysis")
        
        # Disease distribution
        st.subheader("Disease Distribution")
        disease_counts = df["Disease"].value_counts()
        fig1 = px.pie(
            values=disease_counts.values,
            names=disease_counts.index,
            title="Distribution of Diseases",
            hole=0.4
        )
        st.plotly_chart(fig1, use_container_width=True)
        
        # Disease trends over time
        st.subheader("Disease Trends Over Time")
        
        # Convert date to datetime if not already
        if df["Date"].dtype != "datetime64[ns]":
            df["Date"] = pd.to_datetime(df["Date"])
            
        # Group by date and disease
        disease_time_data = df.groupby([pd.Grouper(key="Date", freq="M"), "Disease"])["Reported Cases"].sum().reset_index()
        disease_time_data["Month"] = disease_time_data["Date"].dt.strftime("%Y-%m")
        
        fig2 = px.line(
            disease_time_data,
            x="Month",
            y="Reported Cases",
            color="Disease",
            title="Monthly Disease Trends",
            markers=True
        )
        st.plotly_chart(fig2, use_container_width=True)
        
        # Severity analysis
        st.subheader("Disease Severity Analysis")
        severity_by_disease = df.groupby(["Disease", "Severity"])["Reported Cases"].sum().reset_index()
        fig3 = px.bar(
            severity_by_disease,
            x="Disease",
            y="Reported Cases",
            color="Severity",
            title="Disease Severity Breakdown",
            barmode="group"
        )
        st.plotly_chart(fig3, use_container_width=True)
    
    with tab3:
        st.header("Location Analysis")
        
        # Select location for detailed analysis
        all_localities = sorted(df["Locality"].unique())
        selected_locality = st.selectbox("Select Locality for Detailed Analysis", all_localities)
        
        # Filter data for selected locality
        locality_df = df[df["Locality"] == selected_locality]
        
        # Location metrics
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Total Cases", f"{locality_df['Reported Cases'].sum():,}")
        with col2:
            most_common_disease = locality_df["Disease"].value_counts().index[0]
            st.metric("Most Common Disease", most_common_disease)
        with col3:
            high_severity = locality_df[locality_df["Severity"] == "High"]["Reported Cases"].sum()
            st.metric("High Severity Cases", f"{high_severity:,}")
        
        # Disease breakdown for location
        st.subheader(f"Disease Breakdown in {selected_locality}")
        location_disease_counts = locality_df["Disease"].value_counts()
        fig4 = px.bar(
            x=location_disease_counts.index,
            y=location_disease_counts.values,
            title=f"Disease Distribution in {selected_locality}",
            labels={"x": "Disease", "y": "Number of Cases"}
        )
        st.plotly_chart(fig4, use_container_width=True)
        
        # Show map for selected location
        st.subheader(f"Map of {selected_locality}")
        location_coords = [locality_df["Latitude"].iloc[0], locality_df["Longitude"].iloc[0]]
        m2 = folium.Map(location=location_coords, zoom_start=15)
        folium.Circle(
            location=location_coords,
            radius=1000,
            color="red",
            fill=True,
            fill_opacity=0.4,
            tooltip=f"{selected_locality} - {most_common_disease}"
        ).add_to(m2)
        folium_static(m2, width=800, height=400)
        
        # Time series for location
        st.subheader(f"Disease Trends in {selected_locality}")
        if locality_df["Date"].dtype != "datetime64[ns]":
            locality_df["Date"] = pd.to_datetime(locality_df["Date"])
        
        location_time_data = locality_df.groupby([pd.Grouper(key="Date", freq="W"), "Disease"])["Reported Cases"].sum().reset_index()
        fig5 = px.line(
            location_time_data,
            x="Date",
            y="Reported Cases",
            color="Disease",
            title=f"Weekly Disease Trends in {selected_locality}",
            markers=True
        )
        st.plotly_chart(fig5, use_container_width=True)
    
    with tab4:
        st.header("User Management")
        
        # Load fresh subscriber data each time
        subscribers_df = load_subscribers()
        
        # Display subscribers
        st.subheader("Subscriber List")
        st.dataframe(subscribers_df, use_container_width=True)
        
        # Subscriber statistics
        if not subscribers_df.empty:
            st.subheader("Subscriber Statistics")
            location_stats = subscribers_df["Location"].value_counts().reset_index()
            location_stats.columns = ["Location", "Number of Subscribers"]
            
            fig6 = px.bar(
                location_stats,
                x="Location",
                y="Number of Subscribers",
                title="Subscribers by Location",
                color="Number of Subscribers",
                color_continuous_scale="Viridis"
            )
            st.plotly_chart(fig6, use_container_width=True)
        
        # Add/Remove subscribers manually
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Add New Subscriber")
            with st.form("add_subscriber", clear_on_submit=True):
                new_email = st.text_input("Email Address")
                new_location = st.selectbox("Location", sorted(df["Locality"].unique()))
                submit_button = st.form_submit_button("Add Subscriber")
                
                if submit_button and new_email:
                    # Check if email already exists
                    if not subscribers_df.empty and new_email in subscribers_df["Email"].values:
                        st.error("This email is already subscribed!")
                    else:
                        new_subscriber = pd.DataFrame([[new_email, new_location]], columns=["Email", "Location"])
                        updated_df = pd.concat([subscribers_df, new_subscriber], ignore_index=True)
                        # Save the updated dataframe
                        try:
                            updated_df.to_csv("subscribers.csv", index=False)
                            st.success(f"Added {new_email} to subscribers!")
                            # Clear any cached data and rerun the app
                            st.rerun()
                        except Exception as e:
                            st.error(f"Error saving data: {e}")
        
        with col2:
            # Remove subscribers
            st.subheader("Remove Subscriber")
            if not subscribers_df.empty:
                email_to_remove = st.selectbox("Select Email to Remove", subscribers_df["Email"].tolist())
                if st.button("Remove Selected Subscriber"):
                    try:
                        updated_df = subscribers_df[subscribers_df["Email"] != email_to_remove]
                        updated_df.to_csv("subscribers.csv", index=False)
                        st.success(f"Removed {email_to_remove} from subscribers!")
                        # Clear any cached data and rerun the app
                        st.rerun()
                    except Exception as e:
                        st.error(f"Error removing subscriber: {e}")
            else:
                st.info("No subscribers to remove.")
        
        # Add debug information to help troubleshoot
        with st.expander("Debug Information"):
            st.write("Current working directory:", os.getcwd())
            st.write("Subscribers file path:", os.path.abspath("subscribers.csv") if os.path.exists("subscribers.csv") else "File does not exist")
            st.write("File permissions:", "Read/Write" if os.path.exists("subscribers.csv") and os.access("subscribers.csv", os.R_OK | os.W_OK) else "Permission issues")
    
    with tab5:
        st.header("Broadcast Alert System")
        
        # Create a broadcast alert
        st.subheader("Send Broadcast Alert")
        
        # Target selection
        alert_target = st.radio("Select Alert Target", ["All Subscribers", "Specific Location"])
        
        if alert_target == "Specific Location":
            target_location = st.selectbox("Select Location", sorted(subscribers_df["Location"].unique()) if not subscribers_df.empty else [])
            target_emails = subscribers_df[subscribers_df["Location"] == target_location]["Email"].tolist() if not subscribers_df.empty else []
        else:
            target_emails = subscribers_df["Email"].tolist() if not subscribers_df.empty else []
        
        st.info(f"This alert will be sent to {len(target_emails)} subscribers.")
        
        # Alert content
        alert_subject = st.text_input("Alert Subject", "🚨 Important Health Alert from Bangalore Health System")
        alert_message = st.text_area("Alert Message", 
                                    "Dear Subscriber,\n\nThis is an important health alert...\n\nStay safe,\nBangalore Health Alert System")
        
        # Send button
        if st.button("Send Broadcast Alert"):
            if not target_emails:
                st.error("No subscribers to send alerts to!")
            else:
                with st.spinner("Sending alerts..."):
                    success_count, failed_emails = send_broadcast_alert(target_emails, alert_subject, alert_message)
                
                st.success(f"Successfully sent alerts to {success_count} subscribers!")
                if failed_emails:
                    st.warning(f"Failed to send alerts to {len(failed_emails)} subscribers.")
                    st.write("Failed emails:")
                    for email in failed_emails:
                        st.write(f"- {email}")
        
        # Alert history (simulated for now)
        st.subheader("Recent Alert History")
        
        # This would normally be stored in a database
        # For demonstration, we'll create a mock history
        alert_history = [
            {"Date": "2025-04-10", "Subject": "Dengue Alert for Andheri", "Recipients": 24},
            {"Date": "2025-04-05", "Subject": "COVID-19 Precautions Update", "Recipients": 156},
            {"Date": "2025-03-28", "Subject": "Malaria Prevention Tips", "Recipients": 103}
        ]
        
        st.table(pd.DataFrame(alert_history))

# Main app flow
if authenticate():
    st.sidebar.success(f"Logged in as {ADMIN_USERNAME}")
    st.sidebar.warning("Logout by refreshing the page")
    admin_dashboard()
else:
    st.title("🏥 Bangalore Health Alert System")
    st.subheader("Admin Access Required")
    st.info("Please log in using the sidebar to access the admin dashboard.")