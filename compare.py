#define imports
import pandas as pd

#file imports
import data_mapping


#create a function to merge data into dictionary such that the dictionary can be converted to dataframe
def merge_dictionaries(policy_names, policy_type, from_values, to_values, port_values, sdwan_values):
 
    def helper_merge(policy_names,col_value_dictionary):
        holder = [] #initialize a holder list

        #loop through policy names and dictionary keys to maintain order and get values
        for policy in policy_names:
            value = col_value_dictionary.get(policy, None) # Use .get() to avoid missing keys
            holder.append(value)
        return holder #return holder to assign as a value to the key
    
    #create a merged dictionary
    merged = {'Policy Name' :policy_names}                            #initialize dictionary
    merged['Policy Type'] = helper_merge(policy_names,policy_type)
    merged['From'] = helper_merge(policy_names,from_values)
    merged['To'] = helper_merge(policy_names, to_values)
    merged['Port'] = helper_merge(policy_names, port_values)
    merged['SD-WAN'] = helper_merge(policy_names, sdwan_values)

    #return merged dictionary
    return merged

#function to remove additional row values from the dataframe, not normally shown on the firewall dashboard
def clean_df(dataframe):
    names = ["Allow-IKE-to-Firebox", "Any From Firebox", "Unhandled Internal Packet", "Unhandled External Packet"]
    df_filtered = dataframe[~dataframe['Policy Name'].isin(names)]

    #create indices for maintaining order
    length = len(df_filtered['Policy Name']) + 1
    order = [i for i in range(1,length)]

    
    df_filtered = df_filtered.copy()                #create a copy of the filtered dataframe since the filtered dataftame is essentially a view. To safetly operate on df, use copy()
    df_filtered['Order'] = order                    #add a column maintaining the order of policies using number

    # Define the new order of columns
    new_column_order = ['Order', 'Policy Name', 'Policy Type', 'From', 'To', 'Port', 'SD-WAN']
    df_filtered = df_filtered[new_column_order]

    return df_filtered

def compare(old_dataframe, new_dataframe):

    #initialize empty dataframes to be returned
    added = pd.DataFrame()
    removed = pd.DataFrame()
    # modified_old = pd.DataFrame()
    # modified_new = pd.DataFrame()
    

    key_columns = ['Policy Name']  #identify unique identifier in the table
    merged_df = pd.merge(old_dataframe, new_dataframe, on=key_columns, how='outer', indicator=True, suffixes=('_old', '_new'))  #merge the dataframes for comparisons
    
    #----ADDITIONS----

    #find added rows
    added_rows_merge = merged_df[merged_df['_merge'] == 'right_only']
    added_rows = new_dataframe[new_dataframe['Policy Name'].isin(added_rows_merge['Policy Name'])]
    added = new_dataframe.loc[new_dataframe.index.isin(added_rows.index.unique().tolist())]


    #----DELETIONS----

    #find deleted rows
    deleted_rows_merge = merged_df[merged_df['_merge'] == 'left_only']
    deleted_rows = old_dataframe[old_dataframe['Policy Name'].isin(deleted_rows_merge['Policy Name'])]
    removed = old_dataframe.loc[old_dataframe.index.isin(deleted_rows.index.unique().tolist())]


    #----MODIFICATIONS----

    #find modifications within the policies
    #Pt.1
    filtered_new_dataframe = new_dataframe.copy()               #create a copy of new dataframe to handle dataframe compare function
    if not added_rows.empty or not deleted_rows.empty:
        filter_index_add = added_rows.index.tolist()            #get indices of added rows
        filter_index_del = deleted_rows.index.tolist()          #get indices of deleted rows

        if filter_index_add:                                    #if there are added rows, drop them from the new dataframe
            filtered_new_dataframe = filtered_new_dataframe.drop(filter_index_add)
        
        if filter_index_del:                                    #if there are deleted rows, add them back to the new dataframe
            filtered_new_dataframe = pd.concat([filtered_new_dataframe, old_dataframe.loc[filter_index_del]])
    #Pt.2
    # Get 'names' that are common to both DataFrames
    common_names = merged_df[merged_df['_merge'] == 'both']['Policy Name']
    df_old_for_compare = old_dataframe[old_dataframe['Policy Name'].isin(common_names)].set_index('Policy Name')
    df_new_for_compare = filtered_new_dataframe[filtered_new_dataframe['Policy Name'].isin(common_names)].set_index('Policy Name')
    
    #Pt.3
    #Align the dataframes with index and column values for comparison
    common_columns = df_old_for_compare.columns.intersection(df_new_for_compare.columns) #ensures that both dfs have same columns
    df_old_for_compare = df_old_for_compare[common_columns] #Assign the common columns to the dataframe
    df_new_for_compare = df_new_for_compare[common_columns]

    common_index = df_old_for_compare.index.intersection(df_new_for_compare.index) #ensures that both dfs have same rows (by label)
    df_old_for_compare = df_old_for_compare.loc[common_index] #assign the common index to dataframes
    df_new_for_compare = df_new_for_compare.loc[common_index]

    #Pt.4
    #comprison only works when the two dataframes are identical wrt. index and column values including order
    modifications = df_old_for_compare.compare(df_new_for_compare)
    mods = modifications.index.unique().tolist() #collect policy names as index values where the changes have been made

    #access the rows using indexes 
    # modified_old = old_dataframe.loc[old_dataframe.index.isin(mods)]
    # modified_new = new_dataframe.loc[new_dataframe.index.isin(mods)]


    return added, removed, mods

def style_dataframes(old_dataframe, new_dataframe):
    #Pt.5 Style Dataframe

    #set index as policy name for both the dataframes
    old_dataframe = old_dataframe.set_index('Policy Name')
    new_dataframe = new_dataframe.set_index('Policy Name')
    
    # Create a mask of changed values for old df
    mask = old_dataframe.copy()
    for col in old_dataframe.columns:
        mask[col] = old_dataframe[col].combine(new_dataframe[col], lambda x, y: x != y)
    
    # Create a mask of changed values for new df
    mask2 = new_dataframe.copy()
    for col in old_dataframe.columns:
        mask2[col] = new_dataframe[col].combine(old_dataframe[col], lambda x, y: x != y)

    '''This part produces full dataframe highlighting cells with changed values'''
    # # Function to apply styling
    # def highlight_changes(col):  
    #     col_name = col.name
    #     return ['color: red; background-color: rgba(255, 255, 0, 0.3);' if changed else '' for changed in mask[col_name]]


    # # Apply styling to df1 using the mask
    
    # styled_df = old_dataframe.style.apply(highlight_changes, axis=0)

    '''This part produces changed dataframe rows highlighting cells with changed values'''
    
    # Step 1: Identify rows where any column has a change
    rows_with_changes_old = mask.any(axis=1)
    
    # Step 2: Slice df1 to get only changed rows
    styled_changed_rows_old = old_dataframe[rows_with_changes_old]

    # Step 3: Apply styling only to those rows
    styled_changed_rows_old = styled_changed_rows_old.style.apply(
        lambda col: [
            'color: red; background-color: rgba(255, 255, 0, 0.1);' if changed else 'color: rgba(3, 3, 3, 0.8);'
            for changed in mask.loc[rows_with_changes_old, col.name]
        ],
        axis=0
    )

    #for new df
    # Step 1: Identify rows where any column has a change
    rows_with_changes_new = mask2.any(axis=1)
    
    # Step 2: Slice df1 to get only changed rows
    styled_changed_rows_new = new_dataframe[rows_with_changes_new]

    # Step 3: Apply styling only to those rows
    styled_changed_rows_new = styled_changed_rows_new.style.apply(
        lambda col: [
            'color: red; background-color: rgba(255, 255, 0, 0.1);' if changed else 'color: rgba(3, 3, 3, 0.8);'
            for changed in mask2.loc[rows_with_changes_new, col.name]
        ],
        axis=0
    )

    #count modificaions per row
    modifications_per_row = mask.sum(axis=1)

    #Group by Policy Name and sum modifications
    modifications_by_policy = modifications_per_row.groupby(modifications_per_row.index).sum().reset_index()
    modifications_by_policy.columns = ['Policy Name', 'Number of Modifications']

    
    # Step 4: Filter only modified policies
    modified_policies = modifications_by_policy[modifications_by_policy['Number of Modifications'] > 0]


    
    return styled_changed_rows_old, styled_changed_rows_new, modified_policies



#-------------------------------------------FUNCTION CALLS----------------------------------------------------------------------
def generate_differences(file1, file2):
    #export previous version to json dictionary
    before = data_mapping.read_parse_xml_to_json(file1)
    #export current version to json dictionary
    after = data_mapping.read_parse_xml_to_json(file2)

    #get policy-names from old and new files
    old_names = data_mapping.extract_policy_name(before)
    new_names = data_mapping.extract_policy_name(after)

    #get mappings from old file
    f_rom_old = data_mapping.get_From_values(before, old_names)
    sdwan_old = data_mapping.get_sdwan(before,old_names)
    policy_type_old = data_mapping.get_policy_type(before, old_names)
    ports_old = data_mapping.get_port_values(before,policy_type_old)
    to_old, extra_old = data_mapping.get_To_values(before, old_names)

    #get mappings from new file
    f_rom_new = data_mapping.get_From_values(after, new_names)
    sdwan_new = data_mapping.get_sdwan(after,new_names)
    policy_type_new = data_mapping.get_policy_type(after, new_names)
    ports_new = data_mapping.get_port_values(after,policy_type_new)
    to_new, extra_new = data_mapping.get_To_values(after, new_names)


    #merge old and new dictionaries containing data
    merged_old = merge_dictionaries(old_names,policy_type_old,f_rom_old, to_old, ports_old, sdwan_old)
    merged_new = merge_dictionaries(new_names, policy_type_new,f_rom_new, to_new, ports_new, sdwan_new)

    #generate dataframes from old and new dictionaries
    df_old = pd.DataFrame(merged_old)
    df_new = pd.DataFrame(merged_new)


    #get filered dataframe for comparison
    old_data = clean_df(df_old)
    new_data = clean_df(df_new)

    '''Uncomment lines below to export data to CSV'''
    # old_data.to_csv('new.csv', index=False)    #add data to csv file for quick preview
    # new_data.to_csv('new.csv', index=False)

    #perform comparison of the two dataframes
    added, removed, mods = compare(old_data,new_data)

    #get the styled dataframe and bar_mods value for bar chart
    styled_old, styled_new, bar_mods = style_dataframes(old_data, new_data)
    
    #return relevant dataframes and values for representation on the dashboard
    return added, removed, mods, styled_old, styled_new, bar_mods

    




