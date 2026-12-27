src=open('get.py').read().split('vm=grab')[0];exec(src)
ol=grab(-139.5,-127,12.5,25,1);np.save('ol1.npy',ol);print(ol.shape)
vm=grab(-102,-32,-16,-2,2);np.save('vm2.npy',vm);print(vm.shape)
