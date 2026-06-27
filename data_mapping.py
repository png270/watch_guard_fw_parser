#define imports
import json
import xmltodict


#function to convert the xml file to json dictionary
def read_parse_xml_to_json(xml_file):
    if xml_file is not None:
        json_dict = json.loads(json.dumps(xmltodict.parse(xml_file.read().decode('UTF-8'))))    #Gets converted from bytes -> dict -> str -> dict
        return json_dict
        
#Gets an item from the entire dictionary
def get_item_from_dict(item_name,jsondict):
    #initialize empty dictionary and list
    item = {}
    flat_item = []
    #extract required-item from json dictionary
    for i in jsondict:
        for j in jsondict[i]:
            if j == item_name:
                item = (jsondict[i][j])
    #traverse the dictionary-item and flatten it
    for i in item:
        for j in item[i]:
            flat_item.append(j)
    return flat_item

#helper function to get nested values - from dictionary containing another dictionary with depth being the length of the key list
def helper_get_nested_value(dictionary, keys):
    for key in keys:
        dictionary = dictionary.get(key)
        if dictionary is None:
            return None
    return dictionary


#function to extrat policy names       
def extract_policy_name(jsondict):
    flat_item = get_item_from_dict('policy-list', jsondict)
    policy_names = []
    for i in flat_item:
        policy_names.append((i.get('name')).replace('-00','')) #clean policy names and add to list
    #return the names
    return policy_names


#helper function to get key and/or values from the policy-list item in the dictionary
def helper_to_get_PolicyList_values(jsondict, policy_names, values, key = None):
    #check if values is a list or a string
    if type(values) == list:
        pass
    else:
        print("Type of Values should be a list, not "+ type(values))

    #Extract policy-related values form the policy-list
    policy_map_item = get_item_from_dict('policy-list', jsondict)
    from_policy = []
    from_policy_key_val = {}
    for i in policy_map_item:
        for j in policy_names:
            if i.get('name') == j or (i.get('name')).replace('-00','') == j:
                if key == None:
                    result = helper_get_nested_value(i,values)
                    from_policy.append(result)
                elif key is True:
                    result = helper_get_nested_value(i,values)
                    from_policy_key_val.setdefault(j,[]).append(result)
            else:
                pass
    if from_policy:
        return from_policy
    elif from_policy_key_val:
        return from_policy_key_val
    else:
        return None

#function to get 'from' values
def get_From_values(jsondict, policy_names):
    #Extract "From-mapping" form the policy-list
    values = ['from-alias-list', 'alias']
    from_policy_map = helper_to_get_PolicyList_values(jsondict, policy_names, values)

    address_map = get_item_from_dict('address-group-list', jsondict)

    
    #helper to get values based on type
    def helper(dictionary):
        map_value = ''
        type_value = dictionary['type']
        if type_value == '1':
            map_value = dictionary['address']
            for addr in address_map: #go to address-list and check the name to get the IP address info for map_values ending in .pcy
                if addr['name'] == map_value:
                    check_type = addr['addr-group-member']['member']['type']
                    if check_type == '1':
                        map_value = addr['addr-group-member']['member']['host-ip-addr']
                    elif check_type == '2':
                        map_value = addr['addr-group-member']['member']['ip-network-addr']    
        elif type_value == '2':
            map_value = dictionary['alias-name']
        return map_value
    
    #From the alias-list, get the actual value of the 'From' Column
    alias_map_item = get_item_from_dict('alias-list', jsondict)

    from_alias_map = {}
    for i in alias_map_item:
        for j in from_policy_map:
            if i.get('name') == j:
                alias_member_value = i['alias-member-list']['alias-member']
                if type(alias_member_value) != list:
                    temp = helper(alias_member_value)
                    from_alias_map.setdefault(j, []).append(temp)
                elif type(alias_member_value) == list:
                    for i in alias_member_value:
                        temp = helper(i)
                        from_alias_map.setdefault(j, []).append(temp)
    
    #Map actual values to the policy-name by cleaning the key string in alias-map
    from_vaues = {}
    for i in from_alias_map:
        new = i.replace('.1.from', '')
        from_vaues[new] = from_alias_map[i]

    return from_vaues

#function to get sdwan values
def get_sdwan(jsondict,policy_names):
    values = ['sdwan-action']
    sdwan_map = helper_to_get_PolicyList_values(jsondict,policy_names,values, True)
    return sdwan_map

#function to get policy type values
def get_policy_type(jsondict, policy_names):
    values = ['service']
    policy_type_map = helper_to_get_PolicyList_values(jsondict, policy_names, values, True)
    return policy_type_map

#function to extract port values, results depends on the policy_type values passed to it
def get_port_values(jsondict, policy_type):
    service_list = get_item_from_dict('service-list', jsondict) #get service-list dictionaries
    links = list({item for sublist in policy_type.values() for item in sublist})  #get unique values from the policy_type values
    
    #define a dictionary to map protocl numbers with their protocol names
    protocol_numbers = {'0':'HOPOPT', '1':'ICMP', '2':'IGMP', '6': 'TCP', '17':'UDP', '47':'GRE', '50':'ESP', '51': 'AH', '58':'ICMPv6','89':'OSPFIGP', '103':'PIM'}
    
    #local helper fucntion to extract values based on the type
    def local_helper(dictionary, protocol_numbers):
        info = '' #initialize a variable to hold the value to be returned
        if dictionary.get('type') == '1':
            protocol = protocol_numbers.get(dictionary.get('protocol'))
            if protocol == 'ICMP' or protocol == 'ICMPv6': #condition to handle values of ICMP protocols
                icmp_type_and_code = dictionary.get('icmp-type') + ', icmp-code:' + dictionary.get('icmp-code') #concatenate the string values
                info = protocol + f'(icmp-type {icmp_type_and_code})'
            elif protocol == 'HOPOPT':
                info = 'any'
            else: #other protocols with type = 1 have only server port value
                server_port = dictionary.get('server-port')
                info = protocol+':'+server_port
            return info
        elif dictionary.get('type') == '2': #type 2 protocols have two port values - start and end server ports
            protocol = protocol_numbers.get(dictionary.get('protocol'))
            start_server_port = dictionary.get('start-server-port')
            end_server_port = dictionary.get('end-server-port')
            info = protocol+':'+start_server_port+','+end_server_port #concatenate the string values
            return info
        else:
            pass
    
    #map port values
    port_map = {} 
    for item in service_list:
        for link in links:
            if item.get('name') == link:
                values = ['service-item', 'member']
                out = helper_get_nested_value(item, values) #get values from nested dictionary
                if type(out) != list:
                    port_map.setdefault(link,[]).append(local_helper(out, protocol_numbers))
                if type(out) == list: #is nested list of port values
                    for dct in out:
                        port_map.setdefault(link,[]).append(local_helper(dct, protocol_numbers))
   
    #return final port mappings
    policy_mapping = get_item_from_dict('policy-list', jsondict)
    ports = {}
    for policy in policy_mapping:
        i = policy["service"]
        for p in port_map:
            if p == i:
                ports[policy.get('name').replace('-00','')] = port_map[p]

    return ports


def extract_address_group(jsondict, alias_map):
    address_group_item = get_item_from_dict('address-group-list', jsondict)
    to_values = {} #Actual 'TO' column Values
    extra_info = {} #this holds the config in .alm names in address

    #local helper function to extract the information from address-grouup
    def local_helper(dictionary):
        type_value = dictionary['addr-group-member']['member']['type']
        if type_value == '1':
            to_val = dictionary['addr-group-member']['member']['host-ip-addr']
            return to_val
        if type_value == '2':
            to_val = dictionary['addr-group-member']['member']['ip-network-addr'] + '('+item['addr-group-member']['member']['ip-mask']+')'
            return to_val
        if type_value == '8':
            to_val = dictionary['addr-group-member']['member']['domain']
            return to_val
    
    #traverse through address group items and alias map to get the actual to values
    for item in address_group_item:
        for map in alias_map:
            for addr_name in alias_map[map]:
                if type(addr_name) == dict:
                    for key in addr_name: #if the address is holding alm values, traverse through them
                        for alm in addr_name[key]:
                            if alm == item.get('name'):
                                extra_info.setdefault(map, []).append(local_helper(item)) #extract info and save to extra config info
                    # add the key value as the To value after checking if its nor already there
                    if key not in to_values.setdefault(map, []): 
                        to_values[map].append(key)
                elif type(addr_name) == str:
                    if item.get('name') == addr_name:
                        if addr_name == 'Any':
                            to_values.setdefault(map, []).append('Any-External') #Any-External has ['0.0.0.0'] value, hence represented by name
                        elif addr_name == 'Firebox':
                            to_values.setdefault(map, []).append('Firebox') #Firebox has ['0.0.0.0'] value, hence represented by name
                        else:
                            to_values.setdefault(map, []).append(local_helper(item))
                else:
                    pass
    #print(extra_info)
    return to_values, extra_info



#function to get 'to' values
def get_To_values(jsondict, policy_names):
    #get names of to-field to check alias list
    values = ['to-alias-list', 'alias']
    to_policy_map = helper_to_get_PolicyList_values(jsondict,policy_names,values) #type list
    to_alias_map = get_item_from_dict('alias-list', jsondict) #list of dictionaries from alias-list


    #local helper function to extract the type 1 and type 2 values, also extracts the .alm address values
    def local_helper(dictionary):
        type_value = dictionary.get('type')  #get the type value from the dictionary
        if type_value == '1':
            address = dictionary.get('address') #if type 1, directly get the address
            return address
        elif type_value == '2': 
            alias_name = dictionary.get('alias-name') #if type 2, get the alias-name
            vals = [] #initialize an empty list to hold values ending in {some_number}.alm
            alias_address = {} #initialize an empty dctionary to hold the list vals
            alias_again = get_item_from_dict('alias-list', jsondict) #get the alias-items once again
            for dct in alias_again: #traverse through it and get the name from the dictionary
                name = dct.get('name')
                if name == alias_name: #match names
                    check_again = dct['alias-member-list']['alias-member'] #get the value to check against for the .alm addresses
                    if type(check_again) != list:
                        alias_address = dct['alias-member-list']['alias-member']['address'] #directly pass the .alm value if its not a list
                    elif type(check_again) == list:
                        for item in check_again:
                            vals.append(item.get('address'))
                        if vals: #if vals exists
                            alias_address[alias_name] = vals #create a dictionary key-value pair holding the .alm values with name
                        else:
                            pass
                    else:
                        pass
                else:
                    pass
            return alias_address #return the alias address value when the type is 2
        else:
            pass

    #Get alias-list mappings
    alias_map = {}
    for dct in to_alias_map:
        for name in to_policy_map:
            if dct.get('name') == name:
                check = dct['alias-member-list']['alias-member']
                if type(check) != list:
                    value = local_helper(check)
                    alias_map.setdefault(name, []).append(value)
                elif type(check) == list:
                    for member in check:
                        value = local_helper(member)
                        alias_map.setdefault(name, []).append(value)
    
    #get to_values from address
    to_address, extra = extract_address_group(jsondict, alias_map)

    #map to policy_name
    policy_mapping = get_item_from_dict('policy-list', jsondict)
    to = {}
    for policy in policy_mapping:
        i = policy['to-alias-list']['alias']
        for t in to_address:
            if t == i:
                to[policy.get('name').replace('-00','')] = to_address[t]
    
    return to, extra
    






        






