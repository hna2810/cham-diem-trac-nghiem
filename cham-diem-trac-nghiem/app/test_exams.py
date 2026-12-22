"""Run python app/test_exams.py. No real student images are required."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from openpyxl import load_workbook
import numpy as np
import cv2
import cham
import mobile
import web

key = {'p1': ['A','B'], 'p2': [['Đ', 'S', '', '']], 'p3': ['1,5 ']}
paper = np.full((1590,1080,3), 240, dtype=np.uint8)
raw = {'sbd':'012345', 'made':'002','flags':[], 'p1':['D', 'B'],
       'p2':[['S','S','','']], 'p3':['2   '], 'warped':paper}
keys = {'002':key,'003':key}
sources = {'002':'test','003':'test'}


def test_desktop():
    with TemporaryDirectory() as folder, patch.object(cham.omr, 'read_image', return_value=raw), \
            patch.object(cham, 'annotate', return_value=paper):
        root = Path(folder)
        args = [None,'sample.jpg',keys,sources,cham.DEFAULT_CFG,{},root/'ket_qua'/'anh_da_cham']
        try:
            cham.process(*args,selected='003')
            raise AssertionError('mismatched code accepted')
        except ValueError as e:
            assert 'khác mã' in str(e)
        row = cham.process(*args,selected='002')
        assert cham.mistakes(row['g']) == ['I.1 · D → A','II.1a · S → Đ','III.1 · 2 → 1,5']
        state = dict(keys=keys,src=sources,results=[row,dict(row,key='003')])
        with patch.object(web,'ROOT',root),patch.object(web,'STATE',state):
            sheet=load_workbook(web.write_session_excel('002')).active
            assert sheet.max_row==4 and sheet['B4'].value=='012345'
            assert len(sheet._images)==1 and sheet._images[0].anchor._from.col==13
            assert 'III.1' in sheet['O4'].value
        ex=mobile.Exam(root,keys,sources)
        buf=cv2.imencode('.jpg',paper)[1].tobytes()
        with patch.object(mobile.time,'monotonic',side_effect=[0,1,2,3.9,4]):
            token=''
            for _ in range(4):
                result=ex.submit(buf,'scan',token)
                assert not result['saved'] and not result['review']
                token=result['token']
            assert ex.submit(buf,'scan',token)['saved']
        assert len(ex.rows)==1 and ex.rows[0]['out'].exists()
        assert len(load_workbook(ex.folder/'bang_diem.xlsx').active._images)==1


if __name__=='__main__':
    test_desktop()
    print('OK PC, selected exam, error text, scan delay, embedded images')
