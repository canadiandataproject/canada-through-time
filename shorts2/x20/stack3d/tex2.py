import re
s=open('/home/claude/x39/tex.py').read();a=s.index("W=np.array(")
s=s[:a]+'''

lat=lat.astype(np.float16);rel=rel.astype(np.float16);cov=cov.astype(np.float16);np.savez('mid.npz',lat=lat,rel=rel,cov=cov,lo=lo.astype(np.float32))
'''
exec(s)
