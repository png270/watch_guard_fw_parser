#file imports
import compare

#dashboard imports
import pandas as pd
import streamlit as st
import plotly.express as px # For interactive plots

#Generate Streamlit Dashboard

st.set_page_config(layout="wide") # Use wide layout for better space utilization
st.markdown(
        """
             <style>
                .block-container {
                    padding-top: 30px;
                    }

            </style>
            <h6>Upload Configuration Files</h6>""",unsafe_allow_html=True)  #css styling to adjust padding from the top

#file uploader from streamlit, returns in-memory, file-like object or None if no file uploaded
uploaded_file1 = st.file_uploader("Upload Old-Config File", type=["xml"], help="To remove uploaded file, click 'X'.")
uploaded_file2 = st.file_uploader("Upload New-Config File", type=["xml"], help="To remove uploaded file, click 'X'.")


#function to run the script, gather necessary data and present it on the dashboard.
def run_script(uploaded_file1, uploaded_file2):
    if uploaded_file1 and uploaded_file2 is not None:
        added, removed, mods, styled_old, styled_new, bar_mods = compare.generate_differences(uploaded_file1, uploaded_file2) #get data from script

        #create tabs for data representation
        tab1, tab2, tab3, tab4 = st.tabs(["Policy Modifications", "Policy Additions", "Policy Removals", "Visual Summary"])
        #TAB 1 - MODIFICATIONS
        with tab1:
            st.markdown("""<h5>Differences</h5>""",unsafe_allow_html=True)
            if len(mods)!=0:
                st.write("Original Configuration")
                st.dataframe(styled_old)
                st.write("Updated Configuration")
                st.dataframe(styled_new)
            else:
                st.write("✅ No modifications were identified.")
        #TAB 2 - ADDITIONS
        with tab2:
            st.write("NEW POLICY ADDITIONS")
            if added.empty == True:
                st.write("✅ No new policies were added.")
            else:
                styled_added = added.style.set_properties(**{'color': 'rgba(3, 3, 3, 0.8)'})
                st.dataframe(styled_added, hide_index=True) #hide_index removes the pandas indexing
        #TAB 3 - DELETIONS
        with tab3:
            st.write("POLICY DELETIONS") 
            if removed.empty == True:
                st.write("✅ No policies were removed.")
            else:
                styled_removed = added.style.set_properties(**{'color': 'rgba(3, 3, 3, 0.8)'})
                st.dataframe(styled_removed, hide_index=True) #hide_index removes the pandas indexing
        #TAB 4 - VISUALS
        with tab4:
            col1, col2 = st.columns(2)
            with col1:
                #added vs removed vs modified policies -- Donut Chart
                plot_dict = {'Category': ['Policy Addition', 'Policy Deletions', 'Policy Modifications'], 'Value':[len(added), len(removed), len(mods)]}
                plot_df = pd.DataFrame(plot_dict)

                # Create the donut chart
                fig_donut = px.pie(plot_df, 
                            values='Value', 
                            names='Category', 
                            title='Policies Added vs Removed vs Modified', 
                            hole=0.5) # The 'hole' parameter creates the donut effect

                # Display the chart
                st.plotly_chart(fig_donut)

            with col2:
                #number of modifications within each poliy -- Bar Chart
                
                fig_bar = px.bar(
                    bar_mods,
                    x='Policy Name',
                    y='Number of Modifications',
                    title='Number of Modifications per Policy',
                    text='Number of Modifications',
                    labels={'Number of Modifications': 'Modifications'}
                )

                fig_bar.update_traces(textposition='outside')
                fig_bar.update_layout(uniformtext_minsize=8, uniformtext_mode='hide')

                st.plotly_chart(fig_bar)
    #check for file uploads
    else:
        st.write("⚠️ Upload both files to continue!") #display warning if both files are not uploaded.

#Run the script
if st.checkbox("Generate Differences"): #checkbox preserves state
    run_script(uploaded_file1,uploaded_file2)