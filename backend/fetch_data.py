# fetch_data.py (Enhanced with pagination support)
import pandas as pd
import time
import os
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import Select, WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.action_chains import ActionChains
from selenium.common.exceptions import TimeoutException, ElementNotInteractableException, StaleElementReferenceException, NoSuchElementException
from webdriver_manager.chrome import ChromeDriverManager

API_URL = "https://vahan.parivahan.gov.in/vahan4dashboard/vahan/view/reportview.xhtml"

def scrape_by_maker_year_wheels(year: int, vehicle_type: str) -> dict:
    """
    Simple scraping function following the exact website sequence:
    1. Set Y-axis to "Maker"
    2. Select Year
    3. Click Refresh
    4. Select Vehicle Type (Wheels)
    5. Scrape data
    
    Args:
        year (int): Year to select (e.g., 2024, 2025)
        vehicle_type (str): "FOUR WHEELER", "TWO WHEELER", or "THREE WHEELER"
    
    Returns:
        dict: {"data": list, "csv_file": str} on success, {"error": str} on failure
    """
    valid_types = ["FOUR WHEELER", "TWO WHEELER", "THREE WHEELER"]
    if vehicle_type not in valid_types:
        return {"error": f"Invalid vehicle type. Use: {valid_types}"}
    
    print(f"Scraping: {year} {vehicle_type} by Maker")
        
    options = webdriver.ChromeOptions()
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
        
    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
    
    try:
        driver.get(API_URL)
        driver.maximize_window()
        wait = WebDriverWait(driver, 30)
        wait.until(EC.presence_of_element_located((By.TAG_NAME, "body")))
        time.sleep(3)
        
        # Step 1: Set Y-axis to "Maker" (PrimeFaces dropdown)
        print("Step 1: Setting Y-axis to Maker...")
        try:
            # Try PrimeFaces dropdown approach first
            yaxis_success = False
            
            # Look for the PrimeFaces dropdown trigger
            yaxis_trigger_selectors = [
                "//div[@id='yaxisVar']//span[contains(@class, 'ui-selectonemenu-trigger')]",
                "//span[@id='yaxisVar']//span[contains(@class, 'ui-selectonemenu-trigger')]",
                "//div[@id='yaxisVar']//div[contains(@class, 'ui-selectonemenu-trigger')]"
            ]
            
            for selector in yaxis_trigger_selectors:
                try:
                    trigger = wait.until(EC.element_to_be_clickable((By.XPATH, selector)))
                    if trigger.is_displayed():
                        print(f"Found Y-axis trigger with selector: {selector}")
                        
                        # Click the trigger to open dropdown
                        driver.execute_script("arguments[0].scrollIntoView(true);", trigger)
                        time.sleep(1)
                        trigger.click()
                        time.sleep(2)
                        
                        # Look for Maker option in the dropdown panel
                        maker_option_selectors = [
                            "//li[@data-label='Maker']",
                            "//li[contains(text(), 'Maker')]",
                            "//div[contains(@class, 'ui-selectonemenu-item') and contains(text(), 'Maker')]",
                            "//li[contains(@class, 'ui-selectonemenu-item') and contains(text(), 'Maker')]"
                        ]
                        
                        for option_selector in maker_option_selectors:
                            try:
                                maker_option = wait.until(EC.element_to_be_clickable((By.XPATH, option_selector)))
                                if maker_option.is_displayed():
                                    print(f"Found Maker option with selector: {option_selector}")
                                    maker_option.click()
                                    time.sleep(2)
                                    print(" Y-axis set to Maker (PrimeFaces)")
                                    yaxis_success = True
                                    break
                            except:
                                continue
                        
                        if yaxis_success:
                            break
                except:
                    continue
            
            if not yaxis_success:
                print(" PrimeFaces approach failed, trying standard Select...")
                # Fallback to standard approach
                yaxis_dropdown = wait_and_interact_with_element(driver, wait, (By.ID, "yaxisVar_input"), "Y-axis")
                if yaxis_dropdown:
                    Select(yaxis_dropdown).select_by_visible_text('Maker')
                    time.sleep(2)
                    print(" Y-axis set to Maker (Standard)")
                    yaxis_success = True
            
            if not yaxis_success:
                return {"error": "Failed to set Y-axis to Maker"}
                
        except Exception as e:
            print(f"Y-axis setting failed: {e}")
            return {"error": f"Failed to set Y-axis: {e}"}
        
        # Step 2: Select Year
        print(f"Step 2: Selecting year {year}...")
        year_dropdown = wait_and_interact_with_element(driver, wait, (By.ID, "selectedYear_input"), "Year")
        if year_dropdown:
            Select(year_dropdown).select_by_value(str(year))
            time.sleep(2)
            print(f" Year set to {year}")
        else:
            return {"error": "Failed to find year dropdown"}
        
        # Step 3: Click Refresh Button
        print("Step 3: Clicking refresh...")
        refresh_success = click_refresh_button_enhanced(driver, wait)
        if not refresh_success:
            return {"error": "Failed to click refresh button"}
        print("Refresh completed")
        
        # Step 4: Select Vehicle Type (Wheels) - Handle both standard and PrimeFaces dropdowns
        print(f"Step 4: Selecting {vehicle_type}...")
        vehicle_success = select_vehicle_type_from_page(driver, wait, vehicle_type)
        if not vehicle_success:
            return {"error": f"Failed to select vehicle type '{vehicle_type}'"}
        
        # Step 5: Extract Data
        print("Step 5: Extracting data...")
        all_data = extract_all_pages_data(driver, wait)
        
        if all_data:
            v_type_short = vehicle_type.replace(" WHEELER", "W").replace(" ", "")
            filename = save_data_to_csv(all_data, year, v_type_short)
            print(f" Success! {len(all_data)} records saved to {filename}")
            return {"data": all_data, "csv_file": filename}
        else:
            return {"data": [], "csv_file": None}
            
    except Exception as e:
        print(f" Error: {e}")
        return {"error": str(e)}
    finally:
        driver.quit()

def scrape_vahan_data(year: int, v_type: str, y_axis_option: str = "Maker") -> dict:
    """
    Scrapes data by automating a real browser with Selenium.
    Enhanced with pagination support to scrape all pages.
    
    Args:
        year (int): Year to select from dropdown
        v_type (str): Vehicle type (4W, 2W, 3W)
        y_axis_option (str): Y-axis option to select (default: "Maker")
    """
    v_type = v_type.upper()
    vehicle_type_map = {
        "4W": "FOUR WHEELER",
        "2W": "TWO WHEELER",
        "3W": "THREE WHEELER"
    }
    if v_type not in vehicle_type_map:
        return {"error": f"Invalid vehicle type '{v_type}'"}

    print(f"Starting Selenium fetch for: {year} - {v_type} - Y-axis: {y_axis_option}...")
        
    options = webdriver.ChromeOptions()
    # Uncomment for headless mode
    # options.add_argument('--headless')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--disable-blink-features=AutomationControlled')
    options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
        
    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
    
    try:
        driver.get(API_URL)
        driver.maximize_window()
        wait = WebDriverWait(driver, 30)
        
        # Wait for page to fully load
        wait.until(EC.presence_of_element_located((By.TAG_NAME, "body")))
        time.sleep(3)
        
        # Step 1: Set Y-axis to specified option
        print(f"Setting Y-axis to: {y_axis_option}...")
        try:
            yaxis_dropdown = wait_and_interact_with_element(
                driver, wait, (By.ID, "yaxisVar_input"), "yaxis dropdown"
            )
            if yaxis_dropdown:
                current_yaxis = Select(yaxis_dropdown).first_selected_option.text
                print(f"Current Y-axis: {current_yaxis}")
                if current_yaxis != y_axis_option:
                    Select(yaxis_dropdown).select_by_visible_text(y_axis_option)
                    time.sleep(2)
                    print(f"Y-axis changed to: {y_axis_option}")
                else:
                    print(f"Y-axis already set to: {y_axis_option}")
        except Exception as e:
            print(f"Y-axis setting issue: {e}")
            return {"error": f"Failed to set Y-axis to '{y_axis_option}': {e}"}
        
        # Step 2: Select vehicle type (Wheels dropdown)
        print(f"\n🚗 Selecting vehicle type: {vehicle_type_map[v_type]}...")
        vtype_dropdown_success = select_vehicle_type_from_page(driver, wait, vehicle_type_map[v_type])
        if not vtype_dropdown_success:
            return {"error": f"Failed to select vehicle type '{vehicle_type_map[v_type]}'"}
        
        # Verify the selection took effect
        print("🔍 Verifying vehicle type selection...")
        time.sleep(2)  # Allow time for any dynamic updates
        
        # Step 3: Select year
        print(f"\n📅 Selecting year: {year}...")
        year_dropdown = wait_and_interact_with_element(
            driver, wait, (By.ID, "selectedYear_input"), "year dropdown"
        )
        if year_dropdown:
            current_year = Select(year_dropdown).first_selected_option.text
            print(f"Current year selection: {current_year}")
            if str(year) != current_year:
                Select(year_dropdown).select_by_value(str(year))
                time.sleep(2)
                new_year = Select(year_dropdown).first_selected_option.text
                print(f"Year changed: {current_year} → {new_year}")
            else:
                print(f"Year already set to: {year}")
        else:
            print("Warning: Could not find year dropdown")
            return {"error": "Failed to locate year dropdown"}
        
        # Step 4: Click refresh button to load the maker data
        print("\n🔄 Clicking refresh button to load maker data...")
        refresh_success = click_refresh_button_enhanced(driver, wait)
        if not refresh_success:
            print("Refresh failed, but continuing to try data extraction...")
        
        # Step 5: Validate that we're getting the right data
        print(f"\n✅ Validating data is for {vehicle_type_map[v_type]} in {year} with Y-axis: {y_axis_option}...")
        validation_success = validate_current_selection(driver, wait, vehicle_type_map[v_type], year)
        if not validation_success:
            print("⚠️ Warning: Could not validate current selections, but continuing...")
        
        # Step 5: Extract data from all pages
        print("Starting pagination data extraction...")
        all_data = extract_all_pages_data(driver, wait)
        
        if all_data:
            print(f"> Success! Found {len(all_data)} total records across all pages.")
            
            # Save data to CSV file
            filename = save_data_to_csv(all_data, year, v_type)
            
            return {"data": all_data, "csv_file": filename}
        else:
            print("> Warning: No data found.")
            return {"data": [], "csv_file": None}
            
    except Exception as e:
        print(f"> An error occurred with Selenium: {e}")
        return {"error": f"Selenium failed: {e}"}
    finally:
        driver.quit()

def extract_all_pages_data(driver, wait, max_pages=100):
    """
    Extract data from all pages by iterating through pagination
    """
    all_data = []
    current_page = 1
    
    while current_page <= max_pages:
        print(f"\n--- Scraping Page {current_page} ---")
        
        # Extract data from current page
        page_data = extract_table_data(driver, wait)
        
        if page_data:
            print(f"Found {len(page_data)} records on page {current_page}")
            all_data.extend(page_data)
        else:
            print(f"No data found on page {current_page}")
        
        # Check if there's a next page and navigate to it
        if not navigate_to_next_page(driver, wait, current_page):
            print("No more pages available or navigation failed")
            break
            
        current_page += 1
        
        # Safety check to prevent infinite loops
        if current_page > max_pages:
            print(f"Reached maximum page limit ({max_pages})")
            break
    
    print(f"\nCompleted pagination: {len(all_data)} total records from {current_page-1} pages")
    return all_data

def navigate_to_next_page(driver, wait, current_page, max_retries=3):
    """
    Navigate to the next page using pagination controls
    """
    for attempt in range(max_retries):
        try:
            print(f"Attempting to navigate to page {current_page + 1} (attempt {attempt + 1})")
            
            # Wait a bit for current page to fully load
            time.sleep(2)
            
            # Strategy 1: Look for specific next page number
            next_page_num = current_page + 1
            next_page_selectors = [
                f"//a[text()='{next_page_num}']",
                f"//span[text()='{next_page_num}']//parent::a",
                f"//button[text()='{next_page_num}']",
                f"//*[@class='ui-paginator-page' and text()='{next_page_num}']",
            ]
            
            next_page_element = None
            for selector in next_page_selectors:
                try:
                    elements = driver.find_elements(By.XPATH, selector)
                    for element in elements:
                        if element.is_displayed() and element.is_enabled():
                            next_page_element = element
                            print(f"Found next page element with selector: {selector}")
                            break
                    if next_page_element:
                        break
                except:
                    continue
            
            # Strategy 2: Look for "Next" button if specific page number not found
            if not next_page_element:
                next_button_selectors = [
                    "//a[contains(@class, 'ui-paginator-next')]",
                    "//button[contains(@class, 'ui-paginator-next')]",
                    "//span[contains(@class, 'ui-icon-seek-next')]//parent::a",
                    "//a[@aria-label='Next Page']",
                    "//*[contains(@class, 'next') and contains(@class, 'paginator')]",
                    "//a[contains(@title, 'Next')]",
                ]
                
                for selector in next_button_selectors:
                    try:
                        next_page_element = driver.find_element(By.XPATH, selector)
                        if next_page_element.is_displayed() and next_page_element.is_enabled():
                            print(f"Found next button with selector: {selector}")
                            break
                    except NoSuchElementException:
                        continue
                    next_page_element = None
            
            # Strategy 3: Look in pagination container
            if not next_page_element:
                try:
                    # Find pagination container
                    paginator_containers = driver.find_elements(By.XPATH, "//*[contains(@class, 'paginator')]")
                    
                    for container in paginator_containers:
                        # Look for clickable elements with the next page number
                        clickable_elements = container.find_elements(By.XPATH, f".//a[text()='{next_page_num}'] | .//button[text()='{next_page_num}'] | .//*[@class='ui-paginator-page' and text()='{next_page_num}']")
                        
                        for element in clickable_elements:
                            if element.is_displayed() and element.is_enabled():
                                next_page_element = element
                                print(f"Found next page in paginator container")
                                break
                        
                        if next_page_element:
                            break
                except:
                    pass
            
            if next_page_element:
                # Check if the element is clickable (not disabled)
                try:
                    element_class = next_page_element.get_attribute("class") or ""
                    if "disabled" in element_class.lower():
                        print("Next page element is disabled - reached end of pages")
                        return False
                except:
                    pass
                
                # Scroll the element into view
                driver.execute_script("arguments[0].scrollIntoView(true);", next_page_element)
                time.sleep(1)
                
                # Store current page indicator before clicking
                old_page_indicators = get_current_page_indicators(driver)
                
                # Click the next page element
                try:
                    # Try regular click first
                    next_page_element.click()
                except ElementNotInteractableException:
                    # Fallback to JavaScript click
                    driver.execute_script("arguments[0].click();", next_page_element)
                
                print(f"Clicked next page element, waiting for page to load...")
                
                # Wait for page to change
                if wait_for_page_change(driver, wait, old_page_indicators, current_page + 1):
                    print(f"Successfully navigated to page {current_page + 1}")
                    return True
                else:
                    print("Page may not have changed, retrying...")
                    if attempt < max_retries - 1:
                        time.sleep(3)
                        continue
            else:
                print(f"No next page element found on attempt {attempt + 1}")
                if attempt < max_retries - 1:
                    time.sleep(2)
                    continue
                    
        except Exception as e:
            print(f"Navigation attempt {attempt + 1} failed: {e}")
            if attempt < max_retries - 1:
                time.sleep(3)
                continue
    
    print("All navigation attempts failed")
    return False

def get_current_page_indicators(driver):
    """
    Get current page indicators to detect page changes
    """
    indicators = {}
    try:
        # Look for current page number
        current_page_elements = driver.find_elements(By.XPATH, "//*[contains(@class, 'ui-paginator-current') or contains(@class, 'active')]")
        for element in current_page_elements:
            indicators['current_page'] = element.text
            break
        
        # Get table content as indicator
        tables = driver.find_elements(By.TAG_NAME, "table")
        if tables:
            # Get first few rows as fingerprint
            rows = tables[0].find_elements(By.TAG_NAME, "tr")[:3]
            indicators['table_fingerprint'] = [row.text for row in rows if row.text.strip()]
    except:
        pass
    
    return indicators

def wait_for_page_change(driver, wait, old_indicators, expected_page, timeout=10):
    """
    Wait for page to change by monitoring indicators
    """
    start_time = time.time()
    
    while time.time() - start_time < timeout:
        try:
            # Wait for any loading to complete
            time.sleep(2)
            
            current_indicators = get_current_page_indicators(driver)
            
            # Check if page number changed
            if 'current_page' in old_indicators and 'current_page' in current_indicators:
                if old_indicators['current_page'] != current_indicators['current_page']:
                    return True
            
            # Check if table content changed
            if 'table_fingerprint' in old_indicators and 'table_fingerprint' in current_indicators:
                if old_indicators['table_fingerprint'] != current_indicators['table_fingerprint']:
                    return True
            
            # Look for page number in pagination
            page_elements = driver.find_elements(By.XPATH, f"//*[contains(@class, 'active') and text()='{expected_page}']")
            if page_elements:
                return True
                
            time.sleep(1)
            
        except:
            time.sleep(1)
            continue
    
    # Fallback: assume change happened if we can't detect it
    print("Could not detect page change, assuming it occurred")
    return True

def wait_and_interact_with_element(driver, wait, locator, element_name, max_retries=3):
    """
    Enhanced element interaction with retries and multiple strategies
    """
    for attempt in range(max_retries):
        try:
            # Wait for element to be present
            element = wait.until(EC.presence_of_element_located(locator))
            
            # Scroll element into view
            driver.execute_script("arguments[0].scrollIntoView(true);", element)
            time.sleep(1)
            
            # Wait for element to be clickable
            element = wait.until(EC.element_to_be_clickable(locator))
            
            print(f"Successfully found {element_name} on attempt {attempt + 1}")
            return element
            
        except (TimeoutException, ElementNotInteractableException, StaleElementReferenceException) as e:
            print(f"Attempt {attempt + 1} failed for {element_name}: {e}")
            if attempt < max_retries - 1:
                time.sleep(2)
                continue
            else:
                print(f"Failed to interact with {element_name} after {max_retries} attempts")
                return None

def select_vehicle_type_from_page(driver, wait, vehicle_type, max_retries=3):
    """
    Enhanced vehicle type selection with better debugging and validation
    """
    for attempt in range(max_retries):
        try:
            print(f"\n=== Vehicle Type Selection Attempt {attempt + 1} ===")
            print(f"Target vehicle type: '{vehicle_type}'")
            
            # Strategy 1: Look for vehicle type specific dropdowns first
            vehicle_dropdown_selectors = [
                "//select[contains(@id, 'vehicle') or contains(@id, 'vType') or contains(@name, 'vehicle')]",
                "//select[option[contains(text(), 'WHEELER') or contains(text(), 'Wheeler')]]",
                "//select[option[contains(text(), 'TWO') or contains(text(), 'THREE') or contains(text(), 'FOUR')]]"
            ]
            
            for selector in vehicle_dropdown_selectors:
                try:
                    vehicle_selects = driver.find_elements(By.XPATH, selector)
                    print(f"Found {len(vehicle_selects)} potential vehicle dropdowns with selector: {selector}")
                    
                    for i, select_elem in enumerate(vehicle_selects):
                        try:
                            select_obj = Select(select_elem)
                            current_selection = select_obj.first_selected_option.text
                            print(f"  Dropdown {i}: Current = '{current_selection}'")
                            
                            # List all options for debugging
                            all_options = [opt.text.strip() for opt in select_obj.options]
                            print(f"  Available options: {all_options}")
                            
                            # Find exact match first, then partial match
                            target_option = None
                            for option in select_obj.options:
                                option_text = option.text.strip()
                                # Exact match check
                                if option_text.upper() == vehicle_type.upper():
                                    target_option = option
                                    print(f"  ✓ Found EXACT match: '{option_text}'")
                                    break
                                # Partial match check
                                elif vehicle_type.upper() in option_text.upper():
                                    target_option = option
                                    print(f"  ✓ Found PARTIAL match: '{option_text}'")
                                    break
                            
                            if target_option:
                                # Scroll element into view
                                driver.execute_script("arguments[0].scrollIntoView(true);", select_elem)
                                time.sleep(1)
                                
                                # Select the option
                                old_selection = select_obj.first_selected_option.text
                                select_obj.select_by_visible_text(target_option.text)
                                time.sleep(2)
                                
                                # Verify selection changed
                                new_selection = select_obj.first_selected_option.text
                                print(f"  Selection changed: '{old_selection}' → '{new_selection}'")
                                
                                if new_selection != old_selection:
                                    print(f" Successfully selected '{new_selection}' from dropdown {i}")
                                    return True
                                else:
                                    print(f" Selection didn't change, trying next dropdown...")
                                    continue
                                    
                        except Exception as select_error:
                            print(f"  Error with dropdown {i}: {select_error}")
                            continue
                            
                except Exception as selector_error:
                    print(f" Error with selector '{selector}': {selector_error}")
                    continue
            
            # Strategy 2: Check ALL select elements on page as fallback
            print("\n--- Checking ALL select elements on page ---")
            all_selects = driver.find_elements(By.TAG_NAME, "select")
            print(f"Found {len(all_selects)} total select elements")
            
            for i, select_elem in enumerate(all_selects):
                try:
                    select_obj = Select(select_elem)
                    current_selection = select_obj.first_selected_option.text
                    all_options = [opt.text.strip() for opt in select_obj.options]
                    
                    # Skip if this dropdown doesn't contain vehicle types
                    has_vehicle_options = any(
                        any(keyword in opt.upper() for keyword in [ 'TWO', 'THREE', 'FOUR'])
                        for opt in all_options
                    )
                    
                    if not has_vehicle_options:
                        continue
                        
                    print(f"Select {i}: Current='{current_selection}', Options={all_options}")
                    
                    # Try to find and select target vehicle type
                    for option in select_obj.options:
                        option_text = option.text.strip()
                        if (vehicle_type.upper() in option_text.upper() or 
                            option_text.upper() in vehicle_type.upper()):
                            
                            print(f"Found match in select {i}: '{option_text}'")
                            
                            # Scroll and select
                            driver.execute_script("arguments[0].scrollIntoView(true);", select_elem)
                            time.sleep(1)
                            
                            old_selection = select_obj.first_selected_option.text
                            select_obj.select_by_visible_text(option_text)
                            time.sleep(2)
                            
                            # Verify selection
                            new_selection = select_obj.first_selected_option.text
                            print(f"Selection result: '{old_selection}' → '{new_selection}'")
                            
                            if new_selection != old_selection:
                                print(f"Successfully selected '{new_selection}'")
                                return True
                            break
                            
                except Exception as select_error:
                    continue
            
            # Strategy 3: Try PrimeFaces dropdowns
            print("\n--- Trying PrimeFaces dropdown approach ---")
            primeFaces_success = select_vehicle_type_primefaces(driver, wait, vehicle_type)
            if primeFaces_success:
                return True
            
            print(f"All strategies failed for attempt {attempt + 1}")
            
        except Exception as e:
            print(f"Vehicle type selection attempt {attempt + 1} failed: {e}")
            
        if attempt < max_retries - 1:
            print(f"⏳ Waiting 3 seconds before retry...")
            time.sleep(3)
    
    print(f" Failed to select vehicle type '{vehicle_type}' after {max_retries} attempts")
    return False

def click_refresh_button_enhanced(driver, wait, max_retries=3):
    """
    Enhanced refresh button clicking specifically for after Y-axis change
    """
    for attempt in range(max_retries):
        try:
            print(f"Enhanced refresh button click attempt {attempt + 1}")
            
            # Get reference to current table before refresh
            old_table = None
            try:
                old_table = driver.find_element(By.CSS_SELECTOR, "table")
            except:
                pass
            
            # Try multiple selectors for refresh button
            refresh_selectors = [
                "//button[contains(., 'Refresh')]",
                "//input[@value='Refresh']",
                "//button[@id='refresh' or contains(@id, 'refresh')]",
                "//*[contains(@class, 'refresh')]",
                "//button[contains(@class, 'ui-button') and contains(., 'Refresh')]",
                "//span[contains(., 'Refresh')]/..",
                "//a[contains(., 'Refresh')]"
            ]
            
            refresh_button = None
            for selector in refresh_selectors:
                try:
                    refresh_button = wait.until(EC.element_to_be_clickable((By.XPATH, selector)))
                    print(f"Found refresh button with selector: {selector}")
                    break
                except TimeoutException:
                    continue
            
            if refresh_button:
                # Scroll button into view
                driver.execute_script("arguments[0].scrollIntoView(true);", refresh_button)
                time.sleep(1)
                
                print("Clicking refresh button...")
                
                # Try multiple click methods
                try:
                    refresh_button.click()
                except ElementNotInteractableException:
                    # Use JavaScript click as fallback
                    driver.execute_script("arguments[0].click();", refresh_button)
                
                print("Refresh button clicked, waiting for data to update...")
                time.sleep(5)  # Longer wait for data to load
                
                # Wait for table to refresh if we had an old table
                if old_table:
                    try:
                        wait.until(EC.staleness_of(old_table))
                        print("Table refresh confirmed")
                    except TimeoutException:
                        print("Table staleness not detected, but continuing...")
                
                # Additional wait for new data to populate
                time.sleep(3)
                
                return True
            else:
                print(f"No refresh button found in attempt {attempt + 1}")
            
        except Exception as e:
            print(f"Enhanced refresh button click attempt {attempt + 1} failed: {e}")
            if attempt < max_retries - 1:
                time.sleep(3)
                continue
    
    print("All refresh attempts failed, continuing without explicit refresh...")
    return False

def save_data_to_csv(data, year, v_type):
    """
    Save the scraped data to a CSV file in the current folder
    """
    try:
        # Create DataFrame from the data
        df = pd.DataFrame(data)
        
        # Generate filename with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"vahan_data_{v_type}_{year}_{timestamp}.csv"
        
        # Get current working directory
        current_dir = os.getcwd()
        filepath = os.path.join(current_dir, filename)
        
        # Save to CSV
        df.to_csv(filepath, index=False, encoding='utf-8')
        
        print(f"Data saved to: {filepath}")
        print(f"File size: {os.path.getsize(filepath)} bytes")
        
        return filename
        
    except Exception as e:
        print(f"Error saving CSV file: {e}")
        return None

def validate_current_selection(driver, wait, expected_vehicle_type, expected_year):
    """
    Validate that the current form selections match what we expect
    """
    try:
        print("🔍 Validating current form selections...")
        
        # Check vehicle type selection
        all_selects = driver.find_elements(By.TAG_NAME, "select")
        vehicle_type_found = False
        
        for select_elem in all_selects:
            try:
                select_obj = Select(select_elem)
                current_selection = select_obj.first_selected_option.text.strip()
                
                # Check if this looks like a vehicle type dropdown
                all_options = [opt.text.strip() for opt in select_obj.options]
                has_vehicle_options = any(
                    any(keyword in opt.upper() for keyword in ['WHEELER', 'TWO', 'THREE', 'FOUR'])
                    for opt in all_options
                )
                
                if has_vehicle_options:
                    print(f"Vehicle type dropdown found: '{current_selection}'")
                    if expected_vehicle_type.upper() in current_selection.upper():
                        print(f" Vehicle type validated: {current_selection}")
                        vehicle_type_found = True
                    else:
                        print(f" Vehicle type mismatch: Expected '{expected_vehicle_type}', Found '{current_selection}'")
                        return False
                    break
                    
            except Exception:
                continue
        
        # Check year selection
        try:
            year_dropdown = driver.find_element(By.ID, "selectedYear_input")
            current_year = Select(year_dropdown).first_selected_option.text
            print(f"Year dropdown found: '{current_year}'")
            
            if str(expected_year) == current_year:
                print(f"Year validated: {current_year}")
            else:
                print(f" Year mismatch: Expected '{expected_year}', Found '{current_year}'")
                return False
                
        except Exception as e:
            print(f" Could not validate year: {e}")
        
        if not vehicle_type_found:
            print(" Could not find vehicle type dropdown for validation")
            return False
            
        print("Validation completed successfully")
        return True
        
    except Exception as e:
        print(f" Validation failed: {e}")
        return False

def select_vehicle_type_primefaces(driver, wait, vehicle_type):
    """
    Enhanced PrimeFaces dropdown handler with better debugging
    """
    try:
        print(f"🔧 Trying PrimeFaces approach for: '{vehicle_type}'")
        
        # Look for PrimeFaces dropdown patterns
        primefaces_selectors = [
            "//div[contains(@class, 'ui-selectonemenu')]",
            "//div[contains(@class, 'ui-dropdown')]", 
            "//span[contains(@class, 'ui-selectonemenu')]",
            "//div[contains(@class, 'ui-selectonemenu-trigger')]/.."
        ]
        
        for selector_idx, selector in enumerate(primefaces_selectors):
            try:
                dropdown_elements = driver.find_elements(By.XPATH, selector)
                print(f"Selector {selector_idx}: Found {len(dropdown_elements)} PrimeFaces elements")
                
                for elem_idx, dropdown in enumerate(dropdown_elements):
                    try:
                        dropdown_text = dropdown.text.strip()
                        print(f"  Element {elem_idx}: '{dropdown_text}'")
                        
                        # Check if this dropdown might contain vehicle types
                        if any(keyword in dropdown_text.upper() for keyword in ['WHEELER', 'TWO', 'THREE', 'FOUR']) or \
                           'SELECT' in dropdown_text.upper() or len(dropdown_text) < 50:  # Likely dropdown text
                            
                            print(f"  → Potential vehicle dropdown found: '{dropdown_text}'")
                            
                            # Try to find and click the trigger
                            trigger_elements = dropdown.find_elements(By.CLASS_NAME, "ui-selectonemenu-trigger")
                            if not trigger_elements:
                                trigger_elements = dropdown.find_elements(By.XPATH, ".//span[contains(@class, 'trigger')]")
                            
                            if trigger_elements:
                                trigger = trigger_elements[0]
                                print(f"  → Clicking dropdown trigger")
                                
                                # Scroll into view and click
                                driver.execute_script("arguments[0].scrollIntoView(true);", trigger)
                                time.sleep(1)
                                driver.execute_script("arguments[0].click();", trigger)
                                time.sleep(2)
                                
                                # Look for the dropdown panel
                                dropdown_id = dropdown.get_attribute("id")
                                if dropdown_id:
                                    panel_id = dropdown_id + "_panel"
                                    try:
                                        panel = wait.until(EC.visibility_of_element_located((By.ID, panel_id)))
                                        print(f"  → Dropdown panel opened: {panel_id}")
                                        
                                        # Find options in the panel
                                        options = panel.find_elements(By.TAG_NAME, "li")
                                        print(f"  → Found {len(options)} options in panel")
                                        
                                        for opt_idx, option in enumerate(options):
                                            option_text = option.text.strip()
                                            print(f"    Option {opt_idx}: '{option_text}'")
                                            
                                            if vehicle_type.upper() in option_text.upper():
                                                print(f"Found matching option: '{option_text}'")
                                                driver.execute_script("arguments[0].click();", option)
                                                time.sleep(2)
                                                print(f"Selected '{option_text}' from PrimeFaces dropdown")
                                                return True
                                        
                                    except TimeoutException:
                                        print(f" Could not open dropdown panel: {panel_id}")
                                        continue
                                        
                    except Exception as elem_error:
                        print(f" Error processing element {elem_idx}: {elem_error}")
                        continue
                        
            except Exception as selector_error:
                print(f"Error with PrimeFaces selector {selector_idx}: {selector_error}")
                continue
        
        print(" PrimeFaces approach failed - no suitable dropdowns found")
        return False
        
    except Exception as e:
        print(f" PrimeFaces selection failed: {e}")
        return False

def extract_table_data(driver, wait, max_retries=3):
    """
    Enhanced table data extraction specifically for the Vahan dashboard table
    """
    for attempt in range(max_retries):
        try:
            print(f"Data extraction attempt {attempt + 1}")
            
            # Wait for the specific table to be present
            wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "table")))
            time.sleep(3)  # Allow time for data to populate
            
            # Look for the data table specifically
            tables = driver.find_elements(By.TAG_NAME, "table")
            print(f"Found {len(tables)} tables on the page")
            
            # Try to find the main data table
            main_table = None
            for i, table in enumerate(tables):
                try:
                    # Check if this table contains vehicle data
                    table_text = table.text.lower()
                    if any(keyword in table_text for keyword in ['vehicle class', 'motor car', 'adapted vehicle', 'omni bus']):
                        main_table = table
                        print(f"Found main data table (table {i})")
                        break
                except:
                    continue
            
            if not main_table:
                print("Could not find main data table, trying pandas on full page...")
                
            # Extract data using pandas
            try:
                df_list = pd.read_html(driver.page_source)
                print(f"Pandas found {len(df_list)} tables")
                
                # Look for the table with vehicle data
                for i, df in enumerate(df_list):
                    print(f"Table {i} shape: {df.shape}")
                    print(f"Table {i} columns: {list(df.columns)}")
                    
                    # Check if this looks like our target table (now with maker data)
                    if df.shape[0] > 0:  # Has data rows
                        # Convert to string to search
                        df_str = df.to_string().lower()
                        if any(keyword in df_str for keyword in ['maker', 'manufacturer', 'maruti', 'tata', 'honda', 'hyundai']) or \
                           any(keyword in df_str for keyword in ['s no', 'serial', 'total']) and df.shape[0] > 3:
                            print(f"Found target table at index {i}")
                            
                            # Clean the data
                            df_clean = clean_vehicle_data(df)
                            if df_clean is not None and len(df_clean) > 0:
                                return df_clean.to_dict(orient='records')
                
                # If no specific table found, return the largest table with data
                if df_list:
                    largest_table = max(df_list, key=lambda x: x.shape[0] * x.shape[1])
                    print(f"Returning largest table with shape: {largest_table.shape}")
                    clean_data = clean_vehicle_data(largest_table)
                    if clean_data is not None:
                        return clean_data.to_dict(orient='records')
                    else:
                        return largest_table.to_dict(orient='records')
                
            except Exception as pandas_error:
                print(f"Pandas extraction failed: {pandas_error}")
                
                # Fallback: manual table extraction
                if main_table:
                    return extract_table_manually(main_table)
            
            if attempt < max_retries - 1:
                print("Retrying data extraction...")
                time.sleep(5)
                continue
            else:
                return []
                
        except Exception as e:
            print(f"Data extraction attempt {attempt + 1} failed: {e}")
            if attempt < max_retries - 1:
                time.sleep(5)
                continue
    
    return []

def clean_vehicle_data(df):
    """
    Clean and process the vehicle data DataFrame
    """
    try:
        # Make a copy to avoid modifying original
        df_clean = df.copy()
        
        # Remove completely empty rows and columns
        df_clean = df_clean.dropna(how='all').dropna(axis=1, how='all')
        
        # If DataFrame is empty after cleaning, return None
        if df_clean.empty:
            return None
            
        # Handle multi-level columns if present
        if hasattr(df_clean.columns, 'nlevels') and df_clean.columns.nlevels > 1:
            # Flatten multi-level columns
            df_clean.columns = ['_'.join(str(col).strip() for col in columns if str(col) != 'nan') 
                               for columns in df_clean.columns.values]
        
        # Clean column names
        df_clean.columns = [str(col).strip().replace('\n', ' ').replace('\r', ' ') for col in df_clean.columns]
        
        # Remove rows that are likely headers appearing in data
        df_clean = df_clean[~df_clean.astype(str).apply(lambda x: x.str.contains('Vehicle|S No|Total', case=False, na=False)).any(axis=1)]
        
        # Reset index
        df_clean = df_clean.reset_index(drop=True)
        
        print(f"Cleaned data shape: {df_clean.shape}")
        print(f"Cleaned columns: {list(df_clean.columns)}")
        
        return df_clean
        
    except Exception as e:
        print(f"Error cleaning data: {e}")
        return df

def extract_table_manually(table):
    """
    Manually extract data from table element as fallback
    """
    try:
        rows_data = []
        rows = table.find_elements(By.TAG_NAME, "tr")
        
        headers = []
        data_started = False
        
        for row in rows:
            cells = row.find_elements(By.TAG_NAME, "td") + row.find_elements(By.TAG_NAME, "th")
            if not cells:
                continue
                
            cell_texts = [cell.text.strip() for cell in cells]
            
            # Skip empty rows
            if not any(cell_texts):
                continue
                
            # Detect header row
            if not data_started and any(keyword in ' '.join(cell_texts).lower() 
                                      for keyword in ['s no', 'vehicle class', 'serial']):
                headers = cell_texts
                data_started = True
                continue
                
            # Collect data rows
            if data_started and cell_texts[0].isdigit():
                row_dict = {}
                for i, value in enumerate(cell_texts):
                    key = headers[i] if i < len(headers) else f"Column_{i}"
                    row_dict[key] = value
                rows_data.append(row_dict)
        
        print(f"Manually extracted {len(rows_data)} rows")
        return rows_data
        
    except Exception as e:
        print(f"Manual extraction failed: {e}")
        return []

# Example usage
if __name__ == "__main__":
    # Example 1: Scrape data with simplified function
    print("=== Using simplified scraping function ===")
    result = scrape_by_maker_year_wheels(
        year=2024, 
        vehicle_type="TWO WHEELER"
    )
    
    if "error" in result:
        print(f"Error: {result['error']}")
    else:
        print(f"Successfully scraped {len(result['data'])} records")
        print(f"Data saved to: {result['csv_file']}")
    
