"""Optional native Qt Quick frontend; requires PySide6. See validation status in README."""
import argparse,sys,json,tempfile,base64
from pathlib import Path
from PySide6.QtCore import QObject,Slot,Property,Signal,QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from lab import Lab,ROOT,rust_path
class Backend(QObject):
    changed=Signal()
    def __init__(self,lab):
        super().__init__();self.lab=lab;self.cat=lab.catalog();self._image='';self._status='Ready';self._details='';self.tmp=tempfile.TemporaryDirectory();self.serial=0
    @Property('QVariantList',constant=True)
    def datasets(self):return list(self.cat)
    @Property(bool,constant=True)
    def rustAvailable(self):return rust_path().exists()
    @Property(str,notify=changed)
    def plotUrl(self):return self._image
    @Property(str,notify=changed)
    def status(self):return self._status
    @Property(str,notify=changed)
    def details(self):return self._details
    @Slot(str,result='QVariantList')
    def recordings(self,dataset):return self.cat.get(dataset,[])
    @Slot(int,result='QVariantList')
    def channels(self,index):return self.lab.info(index)['channels']
    @Slot(int,int,str,int,float,int,float,str,str,str)
    def process(self,index,channel,method,m,fc,order,sigma,baseline,window,engine):
        try:
            r=self.lab.run(index,channel,method=method,m=m,fc=fc,order=order,sigma=sigma,baseline=baseline,window=window,engine=engine);self.serial+=1;p=Path(self.tmp.name)/f'{self.serial}.png';p.write_bytes(base64.b64decode(r['plot'].split(',',1)[1]));self._image=QUrl.fromLocalFile(str(p)).toString();self._status='PASS | '+r['engine']+' | '+r['unit'];self._details=json.dumps(r['stats'],indent=2)+'\n\nArchived Stage 8 evaluation (not live prediction)\n'+ '\n'.join(f"{v['variant']} | {v['model']} | {v['validation']} | {v['scope']} | accuracy={v['accuracy']} R²={v['r2']} RMSE={v['rmse']}" for v in r['metrics'])
        except Exception as e:self._status='ERROR: '+str(e)
        self.changed.emit()
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('data',type=Path);a=p.parse_args();app=QGuiApplication(sys.argv[:1]);engine=QQmlApplicationEngine();backend=Backend(Lab(a.data));engine.rootContext().setContextProperty('backend',backend);engine.load(QUrl.fromLocalFile(str(ROOT/'qml/Main.qml')));sys.exit(app.exec() if engine.rootObjects() else 1)
