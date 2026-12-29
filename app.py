import io, os, zipfile, csv, hashlib
from collections import Counter
from pathlib import PurePosixPath
import streamlit as st
from PIL import Image, UnidentifiedImageError

st.set_page_config(page_title='Image Size Sorter', page_icon='🖼️', layout='wide')

st.markdown('''<style>
.block-container{padding-top:2rem;max-width:1200px}
.hero{padding:26px 28px;border-radius:18px;background:linear-gradient(120deg,#182235,#34445f);color:white;margin-bottom:22px}
.hero h1{font-size:2rem;margin:0 0 8px}.hero p{color:#d8e1ee;margin:0}
.metric{padding:16px;border:1px solid #e5e7eb;border-radius:14px}
.small{color:#64748b;font-size:.9rem}
</style>
<div class="hero"><h1>🖼️ Image Size Sorter</h1><p>Scan images from multiple folders and sort them automatically by exact width × height.</p></div>''', unsafe_allow_html=True)

st.subheader('1. Image renaming settings')
st.write('Choose the filename details. The image dimensions and file extension are detected automatically.')
r1,r2,r3=st.columns(3)
with r1:
    brand=st.selectbox('Brand',['--','el','lm','av','bb','mac','clq','jo','origins'],index=0)
with r2:
    level=st.selectbox('Level',['--','sku','prod','smoosh'],index=0)
with r3:
    sku_code=st.text_input('SKU / Code',placeholder='H8W901')
r4,r5,r6=st.columns(3)
with r4:
    region_name=st.text_input('Region Name',placeholder='KR')
with r5:
    prod_id=st.text_input('Prod ID',placeholder='212436')
with r6:
    index_values=st.text_input('Index',value='0',help='Enter one index (e.g. 0) or a comma-separated sequence (e.g. 0,1,2).')
st.caption('Filename format: brand_level_code_widthxheight_index.extension. Region Name and Prod ID are retained as reference details and are not added to the filename.')
rename_enabled=st.checkbox('Rename images using the selected details',value=True)
st.divider()
st.subheader('2. Upload images or folders')
st.write('You can add one folder or group of images at a time. Click Scan & Sort to add them to your batch, then select the next folder. Download everything together in one ZIP when finished.')
zip_uploads = st.file_uploader('Upload ZIP file(s)', type=['zip'], accept_multiple_files=True, key='zip_uploads', help='Select one or more ZIP files. Maximum size: 1 GB per ZIP file.')
image_uploads = st.file_uploader('Upload individual images', type=['jpg','jpeg','png','webp','bmp','tif','tiff','gif'], accept_multiple_files=True, key='image_uploads', help='Select multiple image files.')
st.markdown('**Upload an entire folder from this computer**')
if 'selected_folder_path' not in st.session_state:
    st.session_state['selected_folder_path'] = ''
if st.button('📁 Browse for folder'):
    try:
        # Run the Windows folder dialog in a separate Python process.
        # This avoids Tkinter thread cleanup errors inside Streamlit's script thread.
        import subprocess, sys
        picker_code = (
            "import tkinter as tk; "
            "from tkinter import filedialog; "
            "r=tk.Tk(); r.withdraw(); r.attributes('-topmost', True); "
            "p=filedialog.askdirectory(title='Select a folder containing images'); "
            "r.destroy(); print(p)"
        )
        picker = subprocess.run(
            [sys.executable, '-c', picker_code],
            capture_output=True, text=True, timeout=180
        )
        chosen = picker.stdout.strip().splitlines()[-1] if picker.stdout.strip() else ''
        if picker.returncode != 0:
            st.error(picker.stderr.strip() or 'Folder picker could not be opened.')
        elif chosen:
            st.session_state['selected_folder_path'] = chosen
    except Exception as e:
        st.error(f'Could not open the folder picker: {e}')
folder_path = st.session_state.get('selected_folder_path', '')
if folder_path:
    st.success(f'Selected folder: {folder_path}')
folder_uploads = []
uploads_present = bool(zip_uploads or image_uploads or folder_uploads or folder_path)

c1,c2,c3 = st.columns(3)
with c1: st.markdown('<div class="metric"><b>Exact dimensions</b><div class="small">Groups images such as 310×414 and 800×800.</div></div>',unsafe_allow_html=True)
with c2: st.markdown('<div class="metric"><b>Original quality</b><div class="small">No resizing or recompression.</div></div>',unsafe_allow_html=True)
with c3: st.markdown('<div class="metric"><b>Excel-friendly report</b><div class="small">CSV report with dimensions and source folder.</div></div>',unsafe_allow_html=True)

if 'batch_images' not in st.session_state:
    st.session_state['batch_images'] = []
if 'batch_hashes' not in st.session_state:
    st.session_state['batch_hashes'] = set()
if 'batch_errors' not in st.session_state:
    st.session_state['batch_errors'] = []

if uploads_present:
    st.info(f'{len(zip_uploads)} ZIP file(s), {len(image_uploads)} individual image(s), and folder selected: {'Yes' if folder_path else 'No'}. Click Scan & Sort to process them.')
    if st.button('🔍 Scan & Sort Images', type='primary', use_container_width=True):
        images=[]; errors=[]; seen=set(st.session_state['batch_hashes'])
        total_sources=len(zip_uploads)+len(image_uploads)+len(folder_uploads)
        progress=st.progress(0, text='Reading uploads…')

        def add_image(data, name, source_label):
            suffix=PurePosixPath(name).suffix.lower()
            if suffix not in {'.jpg','.jpeg','.png','.webp','.bmp','.tif','.tiff','.gif'}:
                return
            try:
                with Image.open(io.BytesIO(data)) as im:
                    width,height=im.size
                    fmt=(im.format or suffix.lstrip('.')).upper()
                key=hashlib.sha256(data).hexdigest()
                if key in seen:
                    errors.append((f'{source_label}: {name}','Duplicate image content skipped'))
                    return
                seen.add(key)
                images.append({
                    'zip':source_label,'source':name,'name':PurePosixPath(name).name,
                    'width':width,'height':height,'format':fmt,'bytes':len(data),'data':data,'hash':key,
                    'rename_enabled':rename_enabled,'brand':brand,'level':level,
                    'sku_code':sku_code.strip(),'region_name':region_name.strip(),
                    'prod_id':prod_id.strip(),'index_values':index_values.strip()
                })
            except (UnidentifiedImageError, OSError, ValueError) as e:
                errors.append((f'{source_label}: {name}',f'Could not read image: {e}'))

        for zidx, uploaded in enumerate(zip_uploads):
            try:
                with zipfile.ZipFile(uploaded) as zf:
                    members=[m for m in zf.infolist() if not m.is_dir() and not m.filename.startswith('__MACOSX/')]
                    for member in members:
                        name=member.filename.replace('\\','/')
                        add_image(zf.read(member),name,uploaded.name)
            except zipfile.BadZipFile:
                errors.append((uploaded.name,'Invalid or damaged ZIP file'))
            progress.progress((zidx+1)/max(1,total_sources),text=f'Reading ZIP: {uploaded.name}')

        offset=len(zip_uploads)
        for i,uploaded in enumerate(image_uploads):
            name=uploaded.name.replace('\\','/')
            add_image(uploaded.getvalue(),name,'Individual uploads')
            progress.progress((offset+i+1)/max(1,total_sources),text=f'Reading image: {name}')

        offset+=len(image_uploads)
        if folder_path:
            allowed={'.jpg','.jpeg','.png','.webp','.bmp','.tif','.tiff','.gif'}
            try:
                folder_files=[]
                for root_dir,_,names in os.walk(folder_path):
                    for filename in names:
                        if os.path.splitext(filename)[1].lower() in allowed:
                            full=os.path.join(root_dir,filename)
                            relative=os.path.relpath(full,folder_path).replace('\\\\','/')
                            folder_files.append((full,relative))
                for i,(full,relative) in enumerate(folder_files):
                    try:
                        with open(full,'rb') as f:
                            add_image(f.read(),relative,os.path.basename(folder_path.rstrip(os.sep)) or 'Folder upload')
                    except OSError as e:
                        errors.append((full,f'Could not read image: {e}'))
                total_entries=max(1,total_sources+len(folder_files))
            except OSError as e:
                errors.append((folder_path,f'Could not scan folder: {e}'))

        progress.empty()
        if images:
            existing_hashes=st.session_state['batch_hashes']
            new_images=[item for item in images if item['hash'] not in existing_hashes]
            st.session_state['batch_images'].extend(new_images)
            st.session_state['batch_hashes'].update(item['hash'] for item in new_images)
            st.session_state['batch_errors'].extend(errors)
            st.success(f'Added {len(new_images)} new image(s) to your batch. Total images collected: {len(st.session_state["batch_images"]):,}.')
        elif errors:
            st.warning('No new readable images were added. Review the issues below.')
        all_images=st.session_state['batch_images']
        all_errors=st.session_state['batch_errors']
        if all_images:
            groups={}
            for item in all_images:
                groups.setdefault((item['width'],item['height']),[]).append(item)
            for dimension_items in groups.values():
                dimension_items.sort(key=lambda item: (
                    item.get('brand',''), item.get('level',''), item.get('sku_code',''),
                    item.get('zip','').lower(), item.get('source','').lower(),
                    item.get('name','').lower(), item.get('hash','')
                ))
            out=io.BytesIO(); report=io.StringIO(); writer=csv.writer(report)
            writer.writerow(['Output folder','Image filename','Source','Original folder/path','Width (px)','Height (px)','Format','File size (bytes)'])
            used=set()
            rename_counters={}
            with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as zout:
                for (w,h),items in sorted(groups.items()):
                    for item_no,item in enumerate(items):
                        source_root=PurePosixPath(item['zip']).stem or 'Images'
                        folder=f'{w}x{h}'
                        base=PurePosixPath(item['name']).stem; ext=PurePosixPath(item['name']).suffix
                        fmt=item['format'].upper()
                        if fmt in {'JPG','JPEG'} or ext.lower() in {'.jpg','.jpeg'}:
                            type_folder='JPG'
                        elif fmt == 'PNG' or ext.lower()=='.png':
                            type_folder='PNG'
                        else:
                            type_folder=''
                        relative_folder=f'{folder}/{type_folder}' if type_folder else folder
                        item_brand=item.get('brand','--')
                        item_level=item.get('level','--')
                        item_code=item.get('sku_code','')
                        if item.get('rename_enabled') and item_brand != '--' and item_level != '--' and item_code:
                            # Simplify dimensions to their aspect ratio (e.g. 1200x1200 -> 1x1).
                            import math
                            divisor=math.gcd(w,h)
                            ratio=f'{w//divisor}x{h//divisor}' if divisor else f'{w}x{h}'
                            counter_key=(item_brand,item_level,item_code,w,h,ext.lower())
                            current_index=rename_counters.get(counter_key,0)
                            raw_indices=[x.strip() for x in item.get('index_values','0').split(',') if x.strip()]
                            if len(raw_indices)>1:
                                idx=raw_indices[current_index % len(raw_indices)]
                            else:
                                try:
                                    idx=str(int(raw_indices[0] if raw_indices else '0')+current_index)
                                except ValueError:
                                    idx=str(current_index)
                            rename_counters[counter_key]=current_index+1
                            new_name=f'{item_brand}_{item_level}_{item_code}_{w}x{h}_{ratio}_{idx}{ext.lower()}'
                        else:
                            new_name=item['name']
                        candidate=f'{relative_folder}/{new_name}'; n=1
                        while candidate.lower() in used:
                            stem=PurePosixPath(new_name).stem
                            candidate=f'{relative_folder}/{stem}_{n}{ext.lower()}'; n+=1
                        used.add(candidate.lower())
                        zout.writestr(candidate,item['data'])
                        writer.writerow([relative_folder,PurePosixPath(candidate).name,item['zip'],item['source'],w,h,item['format'],item['bytes']])
                zout.writestr('image_size_report.csv',report.getvalue().encode('utf-8-sig'))
                if all_errors:
                    err=io.StringIO(); ew=csv.writer(err); ew.writerow(['File','Issue']); ew.writerows(all_errors)
                    zout.writestr('skipped_or_error_files.csv',err.getvalue().encode('utf-8-sig'))
            st.session_state['sort_result']={'zip':out.getvalue(),'images':all_images,'groups':groups,'errors':all_errors}


if 'sort_result' in st.session_state:
    result=st.session_state['sort_result']
    images=result['images']; groups=result['groups']
    st.divider()
    st.subheader('3. Batch results — all added folders')
    a,b,c,d=st.columns(4)
    a.metric('Images collected',f'{len(images):,}')
    b.metric('Unique dimensions',len(groups))
    c.metric('Duplicate files skipped',sum('Duplicate' in e[1] for e in result['errors']))
    d.metric('Other issues',sum('Duplicate' not in e[1] for e in result['errors']))
    rows=[]
    for (w,h),items in sorted(groups.items()):
        rows.append({'Dimensions':f'{w} × {h}','Images':len(items)})
    st.dataframe(rows,use_container_width=True,hide_index=True)
    st.download_button(
        '⬇️ Download all folders together (ZIP)',
        data=result['zip'],
        file_name='Sorted_Images_Batch.zip',
        mime='application/zip',
        type='primary',
        use_container_width=True,
        key='download_all_batch'
    )
    st.caption('This single ZIP combines images from every folder added to the batch into shared dimension folders (for example, all 255x255 images together), with JPG and PNG subfolders and a CSV report. Source folder names are recorded in the report, not used as separate output folders.')
    if st.button('🗑️ Clear batch and start again'):
        for key in ['batch_images','batch_hashes','batch_errors','sort_result']:
            st.session_state.pop(key, None)
        st.session_state['selected_folder_path']=''
        st.rerun()
    if result['errors']:
        with st.expander(f'Skipped files and issues ({len(result["errors"])})'):
            st.dataframe([{'File':x,'Issue':y} for x,y in result['errors']],use_container_width=True,hide_index=True)

st.divider()
st.caption('Supported image formats: JPG, JPEG, PNG, WebP, BMP, TIFF and GIF. Processing happens during your session; files are not stored in a database.')
