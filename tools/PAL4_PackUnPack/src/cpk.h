#pragma once
using namespace std;


typedef unsigned long long QWORD;

#define FILETYPE_FOLDER 0x00003
#define FILETYPE_FILE   0x20001

typedef struct  _RST_DATA_INDEXLIST {
	DWORD   VID;//VID
	DWORD   Rev2;//02节点种类FILETYPE_FOLDER 0x00003 FILETYPE_FILE   0x20001
	DWORD   ParentVID;//03上级ID
	DWORD   Offset;     //04文件位置 - 0xC
	DWORD   LzoSize;  //05加密后长度 - 0x10
	DWORD   FileSize;  //06解密后长度 - 0x14
	DWORD   RevFnLen;//07 名称长度
	DWORD   _08dwEnd;//08 结束
}_DATA_LIST;

typedef struct DBINFO //用于储存被压缩的.db文件的信息，以及计算一些额外的参数
{
	_DATA_LIST* pdataList = nullptr;//解密后读取，储存被压缩的.db文件的信息

	DWORD originalIndex;//用于排列的数据，除了排序，其他可以无视。表示该DB未被排序前的index
	DWORD beg;//起始位置
	DWORD end;//结束位置
	DWORD size;//大小
	string name;//文件名
    string nameWithDir;//文件名+路径
	bool isDir;//是否是文件夹

}DBINFO;


typedef struct SORT_PARAM //用于排序的临时结构体
{
	int offset;//文件数据起始偏移
	int index;//序列
}SORT_PARAM;

typedef struct FILEINFO //用于排序的临时结构体
{
	string fileName;//文件数据起始偏移
	string fullName;//序列
	string nameWithDir;//文件名+路径
}FILEINFO;

typedef struct  _PACKFILE_HEADER_INFO {
	DWORD   _01dwLogon; //0x1A545352 "RST"
	DWORD   _02dwUnk; //04
	DWORD   _03dwIndexSeek; //08 = 0X80 = pIndex数据起始偏移，解密后可读取压缩的DB文件信息
	DWORD   _04dwDataSeek; //0C = 0X100080 = 压缩数据起始偏移
	DWORD   _05dwLenSub; //10
	DWORD   _06dwFileNum; //14
	DWORD   _07dwUnk; //18
	DWORD   _08dwUnk; //1C
	DWORD   _09dwUnk; //20
	DWORD   _0AdwUnk; //24
	DWORD   _0BdwUnk; //28
	DWORD   _0CdwFileSize; //2C
	DWORD   _10dwUnk[0x14]; //30
}_HEADER_INFO, _HEADERINFO;



class CPK
{
public:
	// User-Defined Destructor
	~CPK() 
	{
		if (buffer != nullptr)
		{
			VirtualFree(buffer, 0, MEM_RELEASE);
			buffer = nullptr;
		}
		if (pdb != nullptr)
		{
			delete[] pdb;
			pdb = nullptr;
		}
	}

	BYTE* buffer = nullptr;//新建一个buffer，复制所有CPK的数据进这个buffer
	_HEADERINFO* headInfo = nullptr;//通常储存在buffer的最开头
	DWORD* pIndex = nullptr;//压缩数据起始地址
	DBINFO* pdb = nullptr;//读取解密后的pIndex获得，本质上是一个列表，里面包含所有被压缩的.db文件的信息
	//该列表按照每个文件被压缩后的数据储存位置进行排序，越前则储存位置越靠前
	DWORD dbnum = NULL;//包含文件数量
	DWORD* pFileSize = nullptr;//储存在buffer里的headInfo里的储存文件大小的地址，方便日后直接修改该数据
	//DWORD residual = NULL;//每段储存数据结束后，不知道是啥的数据大小
	//DB文件压缩后的数据结构
	//压缩数据+db文件名+一小段不知道是什么的数据
	//residual用于记录，最后一个db文件结束后，这段不知道是啥的数据的大小

	void initImport(const char* filename);
	void dbInit();
};
class FileDir
{
public:
	string cur_Path;
	string cpk_Path;
	string db_Path;
	FILEINFO cpk;
	vector<FILEINFO> resFiles;
	DWORD cpkSize;
	string outFile;

	bool Init();
};

void SetFileSeekBnry(ifstream& file, DWORD offet);
QWORD GetFileSizeBnry(ifstream& file);
void SetFileSeekBnry(ofstream& file, DWORD offet);
QWORD GetFileSizeBnry(ofstream& file);

DWORD CopyFile2BufferBnry(BYTE* Dst, ifstream& Src, QWORD Src_beg, QWORD Src_end);
DWORD CopyBuffer2FileBnry(ofstream& Dst, QWORD Dst_beg, BYTE* Src, QWORD size);
DWORD CopyFile2FileBnry(ofstream& Dst, QWORD Dst_beg, ifstream& Src, QWORD Src_beg, QWORD Src_end);
void EncIndex(DWORD* pdat, DWORD dwnum, DWORD* pkey);
void DecIndex(DWORD* pdat, DWORD dwnum, DWORD* pkey);
void InsertSort(SORT_PARAM* arr, int size);
void GetFilesInDir(string path, vector<string>& file,bool isRecur);
void GetOneFileInDir(string path, string& file);
string GetFileNameFromFullName(string fullName);
DWORD GetFileSize(string fullName);
void CompressData(string fullName, BYTE* inputBuffer, BYTE* outputBuffer, DWORD& in_len, DWORD& out_len);